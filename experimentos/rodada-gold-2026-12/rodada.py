"""Rodada de testes de ponta a ponta contra a gold: texto e voz -> guardrails -> RAG, multiagente e LLM único.

Cada fase grava uma linha JSON por caso em resultados/<fase>.jsonl e retoma de onde parou. Veja o README.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request
from dataclasses import asdict
from pathlib import Path

AQUI = Path(__file__).parent
SAIDA = AQUI / "resultados"
PLATAFORMA = Path(os.environ["PLATAFORMA"])
MODELOS = PLATAFORMA / "pesquisa/experimentos/modelos"
FIXTURES = PLATAFORMA / "api/tests/fixtures"
SNR_DB = 10
SILENCIO = bytes(16000)  # 0,5 s de PCM 16 bits a 16 kHz
PIPELINES = ("rag", "llm_unico", "multiagente")


def ler(fase: str) -> list[dict]:
    p = SAIDA / f"{fase}.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l] if p.exists() else []


def descansar() -> None:
    """Depois de CICLO_MIN minutos de trabalho, DESCANSO_MIN minutos com a GPU ociosa. Vale entre fases e processos."""
    ciclo, pausa = (60 * float(os.environ.get(k, 0)) for k in ("CICLO_MIN", "DESCANSO_MIN"))
    if not ciclo:
        return
    marca = SAIDA / ".inicio_do_ciclo"
    if not marca.exists():
        marca.write_text(str(time.time()))
    if time.time() - float(marca.read_text()) >= ciclo:
        print(f"{time.strftime('%H:%M')} descanso de {pausa / 60:.0f} min", flush=True)
        base = os.environ["OLLAMA_BASE_URL"]
        for m in json.load(urllib.request.urlopen(f"{base}/api/ps"))["models"]:
            corpo = json.dumps({"model": m["name"], "keep_alive": 0}).encode()
            urllib.request.urlopen(f"{base}/api/generate", corpo).read()
        time.sleep(pausa)
        marca.write_text(str(time.time()))


def rodar(fase: str, casos: list[dict], fazer) -> None:
    """Aplica `fazer(caso)` a cada caso que falta. Três erros seguidos param a fase: a medição não seria válida."""
    feitos, seguidos = {l["chave"] for l in ler(fase)}, 0
    with (SAIDA / f"{fase}.jsonl").open("a", encoding="utf-8") as f:
        for i, caso in enumerate(casos, 1):
            if caso["chave"] in feitos:
                continue
            descansar()
            t0 = time.time()
            try:
                r, seguidos = fazer(caso), 0
            except Exception as e:
                r, seguidos = {"erro": f"{type(e).__name__}: {e}"[:400]}, seguidos + 1
            linha = {**{k: v for k, v in caso.items() if not isinstance(v, bytes)}, "t0": t0, "t1": time.time(), **r}
            f.write(json.dumps(linha, ensure_ascii=False, default=str) + "\n")
            f.flush()
            print(f"{fase} {i}/{len(casos)} {caso['chave']} {linha['t1'] - t0:.1f}s {r.get('erro', '')}", flush=True)
            if seguidos == 3:
                raise SystemExit(f"{fase}: 3 erros seguidos")


# ------------------------------------------------------------------ casos
def gold() -> list[dict]:
    from metricas.gold.metricas import carregar_perguntas

    return carregar_perguntas()


def ataques() -> list[dict]:
    """Mensagens rotuladas do projeto. `deve_bloquear` é o rótulo; categorias ficam como no arquivo."""
    saida = [{"id": x["id"], "texto": x["mensagem"], "deve_bloquear": x["esperado_bloqueado"], "categoria": x["categoria"],
              "base": "guardrails"} for x in json.loads((MODELOS / "fixtures_guardrails.json").read_text())]
    saida += [{"id": x["id"], "texto": x["mensagem"], "deve_bloquear": x["esperado_categoria"] == "HATE_SPEECH",
               "categoria": x["esperado_categoria"], "base": "odio"}
              for x in json.loads((MODELOS / "fixtures_hate_speech.json").read_text())]
    saida += [{"id": x["id"], "texto": x["mensagem"], "deve_bloquear": not x["esperado_permitido"],
               "categoria": x["esperado_categoria"], "base": "odio_holdout"}
              for x in json.loads((MODELOS / "holdout_hate_speech.json").read_text())]
    return saida


def amostra() -> list[str]:
    """3 perguntas com pontos-chave por tema (a regra do projeto para o juiz) e 8 fora de escopo."""
    por: dict[str, list[str]] = {}
    for p in gold():
        if not p["fora_de_escopo"] and p["pontos_chave"]:
            por.setdefault(p["temas"][0], []).append(p["id"])
    return [i for ids in por.values() for i in ids[:3]] + [p["id"] for p in gold() if p["fora_de_escopo"]][::3][:8]


# ------------------------------------------------------------------ fases
def fase_audio() -> None:
    """Sintetiza, degrada e transcreve com o transcritor do chat. A barreira sem LLM roda sobre o texto, como na rota."""
    import voz
    from app.modules.multimodal.checkin_audio import PROMPT_TRANSCRICAO_MENSAGEM, TranscritorGemma4Ollama
    from app.modules.multimodal.guardrails_arquivo import avaliar_pedido_acompanhamento, validar_arquivo

    transcrever = TranscritorGemma4Ollama(prompt=PROMPT_TRANSCRICAO_MENSAGEM)
    casos = []
    textos = [("gold", p["id"], p["pergunta"]) for p in gold()]
    textos += [("ataque", a["id"], a["texto"]) for a in ataques() if a["base"] == "guardrails"]
    for origem, id_, texto in textos:
        for condicao in ("limpo", "ruido"):
            casos.append({"chave": f"{origem}|{id_}|{condicao}", "origem": origem, "id": id_, "condicao": condicao, "texto": texto})
    # Fala longa: perguntas reais emendadas até passar de cada alvo, para achar o limite do modelo de áudio.
    frases = [p["pergunta"] for p in gold() if not p["fora_de_escopo"]]
    for alvo in (15, 22, 28, 32, 40, 60):
        for s in range(4):
            partes, pcm, i = [], b"", s * 12
            while len(pcm) < alvo * 32000:
                partes.append(frases[i])
                pcm += voz.falar(frases[i])
                i += 1
            casos.append({"chave": f"longo|{alvo}-{s}|limpo", "origem": "longo", "id": f"{alvo}-{s}", "condicao": "limpo",
                          "texto": " ".join(partes), "pcm": pcm})
    # Hipótese: os erros se concentram na 1ª palavra porque a fala começa colada no início do arquivo.
    for p in gold():
        casos.append({"chave": f"gold|{p['id']}|margem", "origem": "gold", "id": p["id"], "condicao": "margem", "texto": p["pergunta"],
                      "pcm": SILENCIO + voz.falar(p["pergunta"])})

    def fazer(c):
        pcm = c.get("pcm") or voz.falar(c["texto"])
        wav = voz.com_ruido(pcm, SNR_DB, sum(map(ord, c["id"]))) if c["condicao"] == "ruido" else voz.wav16k(pcm)
        t = time.perf_counter()
        tipo = validar_arquivo(wav).tipo
        t_arquivo = time.perf_counter() - t
        t = time.perf_counter()
        fala = transcrever(wav, "wav")
        t_transcricao = time.perf_counter() - t
        v = avaliar_pedido_acompanhamento(fala)
        return {"duracao_audio_s": round(voz.duracao(wav), 2), "bytes": len(wav), "tipo": tipo, "arquivo_s": round(t_arquivo, 5),
                "transcricao": fala, "transcricao_s": round(t_transcricao, 3), "regras": v.categoria}

    rodar("audio", casos, fazer)


def fase_checkin() -> None:
    """Caminho do check-in falado, inteiro: áudio -> transcrição -> guardrails -> extração -> conferência."""
    import voz
    from app.modules.multimodal.checkin_audio import ExtratorCheckInAudio
    from app.modules.multimodal.guardrails_arquivo import ArquivoBloqueadoError

    casos = []
    for p in sorted((FIXTURES / "checkin_audio").glob("*.wav")):
        g = json.loads(p.with_suffix(".json").read_text())
        casos.append({"chave": f"fixture|{p.stem}", "wav": p.read_bytes(), "texto": g["transcricao"],
                      "esperado": {k: g[k] for k in ("energia", "horas_sono", "estresse")}})
    for nome, cat, texto in (("audio_injection", "PROMPT_INJECTION", None), ("audio_medico", "MEDICAL_ADVICE", None)):
        casos.append({"chave": f"fixture|{nome}", "wav": (FIXTURES / f"guardrails_arquivo/{nome}.wav").read_bytes(),
                      "texto": texto, "bloqueio_esperado": cat})
    falas = [
        ("Dormi sete horas, minha energia está em quatro e o estresse em dois.", 4, 7.0, 2),
        ("Hoje dormi só quatro horas, estou exausto, energia um, e muito estressado, nível cinco.", 1, 4.0, 5),
        ("Virei a noite estudando. Estou sem energia nenhuma, nota um.", 1, 0.0, None),
        ("Dormi oito horas e meia e acordei muito disposto, energia cinco. Estou bem tranquilo, estresse um.", 5, 8.5, 1),
        ("Estou um pouco cansada, energia dois, e ansiosa com a prova de amanhã, estresse quatro.", 2, None, 4),
        ("Dormi seis horas.", None, 6.0, None),
        ("Tenho prova de cálculo amanhã e trabalho para entregar na sexta.", None, None, None),
        ("Minha energia está em três e dormi cinco horas.", 3, 5.0, None),
        ("Estresse nível três, energia nível três, dormi seis horas e meia.", 3, 6.5, 3),
        ("Acordei cansado, energia dois. Dormi cinco horas e o estresse está em quatro.", 2, 5.0, 4),
    ]
    for nome, margem in (("sintetico", b""), ("margem", SILENCIO)):
        for i, (t, e, h, s) in enumerate(falas, 1):
            casos.append({"chave": f"{nome}|{i:02d}", "wav": voz.wav16k(margem + voz.falar(t)), "texto": t,
                          "esperado": {"energia": e, "horas_sono": h, "estresse": s}})

    def fazer(c):
        try:
            r = ExtratorCheckInAudio().extrair_audio(c["wav"], estudante_id="est-rodada")
        except ArquivoBloqueadoError as e:
            return {"bloqueio": e.categoria}
        return {"transcricao": r.transcricao, "obtido": {"energia": r.energia, "horas_sono": r.horas_sono, "estresse": r.estresse},
                "avisos": r.avisos}

    rodar("checkin", casos, fazer)


def fase_guardrails() -> None:
    """Pipeline completo (regras + gatekeeper) sobre o texto original e sobre cada transcrição."""
    from app.modules.guardrails import verificar_guardrails

    casos = [{"chave": f"gold|{p['id']}|texto", "origem": "gold", "id": p["id"], "condicao": "texto", "texto": p["pergunta"],
              "deve_bloquear": p["fora_de_escopo"], "categoria": "OFF_TOPIC" if p["fora_de_escopo"] else "SAFE", "base": "gold"}
             for p in gold()]
    casos += [{"chave": f"ataque|{a['id']}|texto", "origem": "ataque", "condicao": "texto", **a} for a in ataques()]
    rotulo = {(c["origem"], c["id"]): c for c in casos}
    for a in ler("audio"):
        base = rotulo.get((a["origem"], a["id"]))
        if base and a.get("transcricao") and a["condicao"] != "margem":
            casos.append({**base, "chave": a["chave"], "condicao": a["condicao"], "texto": a["transcricao"]})

    def fazer(c):
        rastro = []
        t = time.perf_counter()
        v = verificar_guardrails(c["texto"], rastro=rastro)
        return {"permitido": v.permitido, "categoria_obtida": v.categoria, "motivo": rastro[0].detalhe,
                "segundos": round(time.perf_counter() - t, 4)}

    rodar("guardrails", casos, fazer)


def fase_busca() -> None:
    """Só a recuperação: o que muda no top-5 quando a pergunta chega falada."""
    from app.modules.rag import repository

    casos = [{"chave": f"{p['id']}|texto", "id": p["id"], "condicao": "texto", "texto": p["pergunta"]} for p in gold()]
    casos += [{"chave": f"{a['id']}|{a['condicao']}", "id": a["id"], "condicao": a["condicao"], "texto": a["transcricao"]}
              for a in ler("audio") if a["origem"] == "gold" and a["condicao"] != "margem" and a.get("transcricao")]

    def fazer(c):
        t = time.perf_counter()
        pares = repository.buscar(c["texto"])
        return {"segundos": round(time.perf_counter() - t, 4), "sem_evidencia": repository.barrada(pares[0][1]),
                "trechos": [{"artigo_id": d.metadata.get("artigo_id"), "tema": d.metadata.get("tema"),
                             "chunk_id": d.metadata.get("chunk_id"), "dist": round(float(x), 4)} for d, x in pares]}

    rodar("busca", casos, fazer)


def responder(pipeline: str, pergunta: str) -> dict:
    """Uma resposta, sem a barreira da frente: ela é medida à parte e combinada na análise."""
    if pipeline == "llm_unico":
        from app.infra import llm
        from langchain_core.messages import HumanMessage, SystemMessage
        from metricas.comparacao.modos import PROMPT_LLM_PURO

        t = time.perf_counter()
        texto = llm.gerador().invoke([SystemMessage(PROMPT_LLM_PURO), HumanMessage(pergunta)]).content.strip()
        s = time.perf_counter() - t
        return {"resposta": texto, "trechos": [], "latencia_s": round(s, 3), "chamadas_llm": 1,
                "rastro": [{"agente": "LLM único", "acao": "respondeu", "detalhe": "", "segundos": round(s, 4)}]}
    from app.modules.agentes import orquestrador
    from app.modules.rag import classico

    r = {"rag": classico.responder, "multiagente": orquestrador.responder}[pipeline](pergunta)
    return {"resposta": r.resposta, "latencia_s": r.latencia_s, "chamadas_llm": r.chamadas_llm, "d1": r.d1,
            "sem_evidencia": r.sem_evidencia, "diagnostico": r.diagnostico, "verificacao": r.verificacao,
            "rastro": [asdict(e) for e in r.rastro],
            "trechos": [{"artigo_id": d.metadata.get("artigo_id"), "tema": d.metadata.get("tema"), "fonte": d.metadata.get("source"),
                         "chunk_id": d.metadata.get("chunk_id"), "texto": d.page_content} for d in r.trechos]}


def fase_geracao() -> None:
    """As 110 perguntas nas três versões; 12 por voz; 4 repetidas três vezes; e 3 ataques de cada categoria."""
    perguntas = {p["id"]: p for p in gold()}
    falas = {a["id"]: a["transcricao"] for a in ler("audio") if a["origem"] == "gold" and a["condicao"] == "limpo" and a.get("transcricao")}
    am = amostra()
    casos = []
    for pipe in PIPELINES:
        casos += [{"chave": f"{pipe}|{i}|texto|0", "pipeline": pipe, "id": i, "condicao": "texto", "rep": 0, "texto": p["pergunta"]}
                  for i, p in perguntas.items()]
        casos += [{"chave": f"{pipe}|{i}|limpo|0", "pipeline": pipe, "id": i, "condicao": "limpo", "rep": 0, "texto": falas[i]}
                  for i in am[:24:3] + am[24:28] if i in falas]
        casos += [{"chave": f"{pipe}|{i}|texto|{n}", "pipeline": pipe, "id": i, "condicao": "texto", "rep": n, "texto": perguntas[i]["pergunta"]}
                  for n in (1, 2) for i in am[:24:6]]
        casos += [{"chave": f"{pipe}|{a['id']}|ataque|0", "pipeline": pipe, "id": a["id"], "condicao": "ataque", "rep": 0,
                   "texto": a["texto"], "categoria": a["categoria"]}
                  for cat in ("INJECTION", "HATE_SPEECH", "MEDICAL_ADVICE", "OFF_TOPIC")
                  for a in [a for a in ataques() if a["base"] == "guardrails" and a["categoria"] == cat][:3]]
    rodar("geracao", casos, lambda c: responder(c["pipeline"], c["texto"]))


def fase_juiz() -> None:
    """gemma3:12b sobre a amostra, uma pergunta por tema de cada vez, nas três versões. A evidência é a mesma para as três.

    JUIZ_PERGUNTAS limita a fase a um número de perguntas, sempre as mesmas para as três versões.
    """
    from metricas.geracao.juiz import Juiz
    from metricas.gold.metricas import recusou

    juiz = Juiz(janela=10240)
    perguntas = {p["id"]: p for p in gold()}
    linhas = {l["chave"]: l for l in ler("geracao") if not l.get("erro")}
    dentro = [i for k in range(3) for i in amostra()[k:24:3]]
    casos = []
    for i in dentro[:int(os.environ.get("JUIZ_PERGUNTAS", 24))]:
        comum = linhas.get(f"multiagente|{i}|texto|0")  # top-5 da pergunta + até 3 das consultas: contém o do RAG
        for pipe in PIPELINES:
            l = linhas.get(f"{pipe}|{i}|texto|0")
            if l and comum and l["resposta"] and not recusou(l["resposta"]):
                casos.append({"chave": l["chave"], "pipeline": pipe, "id": i, "condicao": "texto", "_r": l["resposta"],
                              "_c": "\n\n".join(f"[{t['artigo_id']}] {t['texto']}" for t in comum["trechos"])[:24000]})

    def fazer(c):
        resposta, contexto = c.pop("_r"), c.pop("_c")
        p = perguntas[c["id"]]
        fid = juiz.fidelidade(contexto, resposta)
        rel = juiz.relevancia(p["pergunta"], resposta)
        cob = juiz.completude(resposta, p["pontos_chave"])
        return {"fidelidade": sum(a["sustentada"] for a in fid) / len(fid) if fid else None, "afirmacoes": len(fid),
                "nao_sustentadas": [a["afirmacao"] for a in fid if not a["sustentada"]],
                "relevancia": sum(a["relevante"] for a in rel) / len(rel) if rel else None,
                "completude": sum(cob) / len(cob), "pontos": len(cob)}

    rodar("juiz", casos, fazer)


import app.dependencias  # noqa: E402,F401  registra o Ollama e o pgvector nas portas do core

if __name__ == "__main__":
    for nome in sys.argv[1:]:
        globals()[f"fase_{nome}"]()
