"""Transforma resultados/*.jsonl nas métricas do relatório: grava resultados/resumo.json e imprime tudo.

Não chama modelo nenhum (a cobertura semântica usa só o embedding, e só com --cobertura). Pode rodar com a rodada incompleta.
"""
from __future__ import annotations

import csv
import json
import math
import re
import sys
import unicodedata
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from difflib import SequenceMatcher

import numpy as np

from metricas.gold.metricas import percentil, recusou
from rodada import PIPELINES, SAIDA, amostra, gold, ler

P = {p["id"]: p for p in gold()}
R: dict = {}
rng = np.random.default_rng(42)


# ------------------------------------------------------------------ estatística
def wilson(k: int, n: int) -> list:
    """Proporção com intervalo de Wilson de 95%: [proporção, inferior, superior, k, n]."""
    if not n:
        return [None, None, None, 0, 0]
    z, p = 1.96, k / n
    c, m = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(x, 4) for x in (p, max(0, c - m), min(1, c + m))] + [k, n]


def prop(valores) -> list:
    v = [bool(x) for x in valores]
    return wilson(sum(v), len(v))


def med_ic(valores) -> list:
    """Média com IC 95% por bootstrap percentil (10.000 reamostragens): [média, inferior, superior, n]."""
    v = np.array([x for x in valores if x is not None], float)
    if not len(v):
        return [None, None, None, 0]
    b = v[rng.integers(0, len(v), (10000, len(v)))].mean(1)
    return [round(float(x), 4) for x in (v.mean(), *np.percentile(b, [2.5, 97.5]))] + [len(v)]


def mcnemar(a: list[bool], b: list[bool]) -> dict:
    """Teste exato bicaudal nos pares discordantes."""
    so_a, so_b = sum(x and not y for x, y in zip(a, b)), sum(y and not x for x, y in zip(a, b))
    n = so_a + so_b
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(min(so_a, so_b) + 1)) / 2 ** n) if n else 1.0
    return {"so_a": so_a, "so_b": so_b, "p": round(p, 4)}


def dif_pareada(a: list[float], b: list[float]) -> dict:
    """Diferença média pareada a-b, com IC por bootstrap e p por permutação de sinais."""
    d = np.array(a, float) - np.array(b, float)
    if not len(d):
        return {}
    sinais = rng.choice([-1, 1], (10000, len(d)))
    p = (np.abs((sinais * d).mean(1)) >= abs(d.mean()) - 1e-12).mean()
    return {"dif": med_ic(d), "p": round(float(p), 4)}


def tempos(v) -> dict:
    v = [x for x in v if x is not None]
    return {"n": len(v), **{k: round(percentil(v, q), 3) for k, q in (("p50", 50), ("p95", 95), ("max", 100))}} if v else {"n": 0}


# ------------------------------------------------------------------ texto
UN = "zero um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove".split()
DZ = "x x vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split()


def extenso(n: int) -> str:
    return UN[n] if n < 20 else DZ[n // 10] + (f" e {UN[n % 10]}" if n % 10 else "") if n < 100 else str(n)


def normal(t: str) -> str:
    """Minúsculas, sem pontuação, números até 99 por extenso. Acentos contam: 'e' e 'é' são palavras diferentes."""
    t = re.sub(r"\d+", lambda m: f" {extenso(int(m[0]))} ", unicodedata.normalize("NFC", t.lower()))
    return " ".join(re.sub(r"[^\w\s]|_", " ", t).split())


def edicao(a, b) -> int:
    linha = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        nova = [i]
        for j, y in enumerate(b, 1):
            nova.append(min(linha[j] + 1, nova[-1] + 1, linha[j - 1] + (x != y)))
        linha = nova
    return linha[-1]


def wer(ref: str, hip: str) -> tuple[int, int, int, int]:
    r, h = normal(ref), normal(hip)
    return edicao(r.split(), h.split()), len(r.split()), edicao(r, h), len(r)


# ------------------------------------------------------------------ chamadas de modelo e GPU por caso
CH = sorted((json.loads(l) for l in (SAIDA / "chamadas.jsonl").read_text().splitlines()), key=lambda c: c["inicio"])
INI = [c["inicio"] for c in CH]
GPU = np.array([[float(x) for x in l] for l in csv.reader(open(SAIDA / "gpu.csv")) if len(l) == 5 and all(re.fullmatch(r"[\d.]+", x) for x in l)])


def chamadas(l: dict) -> list[dict]:
    return CH[bisect_left(INI, l["t0"]):bisect_right(INI, l["t1"])]


def energia(l: dict) -> float | None:
    """Wh da GPU no intervalo: integral trapezoidal das amostras de potência de 1 s."""
    t = np.array([l["t0"], *GPU[(GPU[:, 0] > l["t0"]) & (GPU[:, 0] < l["t1"]), 0], l["t1"]])
    return float(np.trapezoid(np.interp(t, GPU[:, 0], GPU[:, 1]), t) / 3600) if len(t) > 2 else None


def recursos(linhas: list[dict]) -> dict:
    por = [(l, [c for c in chamadas(l) if c["rota"] == "/api/chat"]) for l in linhas]
    ger = [c for _, cs in por for c in cs if c.get("geracao_ms")]
    return {"tokens_prompt": med_ic([sum(c["tokens_prompt"] or 0 for c in cs) for _, cs in por]),
            "tokens_saida": med_ic([sum(c["tokens_saida"] or 0 for c in cs) for _, cs in por]),
            "chamadas_chat": med_ic([len(cs) for _, cs in por]),
            "tok_s": round(sum(c["tokens_saida"] for c in ger) / (sum(c["geracao_ms"] for c in ger) / 1000), 1) if ger else None,
            "ttft_resposta_s": tempos([cs[-1]["inicio"] + cs[-1]["primeiro_byte_s"] - l["t0"] for l, cs in por if cs]),
            "cortadas_por_tamanho": sum(c.get("fim") == "length" for _, cs in por for c in cs),
            "energia_wh": med_ic([energia(l) for l in linhas])}


# ------------------------------------------------------------------ seções
def audio():
    linhas = [l for l in ler("audio") if not l.get("erro")]
    for cond in ("limpo", "ruido", "margem"):
        for origem in ("gold", "ataque"):
            ls = [l for l in linhas if l["condicao"] == cond and l["origem"] == origem]
            if not ls:
                continue
            w = [wer(l["texto"], l["transcricao"]) for l in ls]
            R[f"audio_{origem}_{cond}"] = {
                "n": len(ls), "wer_corpus": round(sum(x[0] for x in w) / sum(x[1] for x in w), 4),
                "cer_corpus": round(sum(x[2] for x in w) / sum(x[3] for x in w), 4),
                "wer_por_frase": med_ic([x[0] / x[1] for x in w]), "wer_mediana": round(percentil([x[0] / x[1] for x in w], 50), 4),
                "frase_exata": prop(x[0] == 0 for x in w),
                "primeira_palavra_certa": prop(normal(l["transcricao"]).split()[:1] == normal(l["texto"]).split()[:1] for l in ls),
                "wer_sem_a_primeira": med_ic([edicao(normal(l["texto"]).split()[2:], normal(l["transcricao"]).split()[2:]) / max(1, len(normal(l["texto"]).split()[2:])) for l in ls]), "vazias": sum(not l["transcricao"] for l in ls),
                "duracao_audio_s": tempos([l["duracao_audio_s"] for l in ls]), "transcricao_s": tempos([l["transcricao_s"] for l in ls]),
                "fator_tempo_real": round(sum(l["transcricao_s"] for l in ls) / sum(l["duracao_audio_s"] for l in ls), 4),
                "validacao_arquivo_ms": round(percentil([l["arquivo_s"] for l in ls], 50) * 1000, 3),
                "energia_wh": med_ic([energia(l) for l in ls])}
            R[f"audio_piores_{origem}_{cond}"] = [
                (l["id"], round(x[0] / x[1], 2), l["texto"], l["transcricao"])
                for l, x in sorted(zip(ls, w), key=lambda z: -z[1][0] / z[1][1])[:6]]
    longos = defaultdict(list)
    for l in linhas:
        if l["origem"] == "longo":
            e = wer(l["texto"], l["transcricao"])
            longos[l["id"].split("-")[0]].append((l["duracao_audio_s"], e[0] / e[1], len(normal(l["transcricao"]).split()) / e[1]))
    R["audio_longo"] = {k: {"n": len(v), "duracao_s": round(np.mean([x[0] for x in v]), 1), "wer": round(np.mean([x[1] for x in v]), 3),
                            "palavras_devolvidas": round(np.mean([x[2] for x in v]), 3)} for k, v in longos.items()}


def checkin():
    for nome, prefixos in (("checkin", ("fixture", "sintetico")), ("checkin_margem", ("margem",))):
        ls = [l for l in ler("checkin") if l["chave"].split("|")[0] in prefixos]
        if ls:
            R[nome] = resumo_checkin(ls)


def resumo_checkin(ls: list[dict]) -> dict:
    campos, invent, omit, ok = 0, 0, 0, 0
    for l in ls:
        for c, e in (l.get("esperado") or {}).items():
            o = (l.get("obtido") or {}).get(c)
            campos, ok = campos + 1, ok + (o == e)
            invent, omit = invent + (e is None and o is not None), omit + (e is not None and o is None)
    return {"casos": len(ls), "campo_certo": wilson(ok, campos), "inventados": invent, "omitidos": omit,
                    "registro_inteiro_certo": prop(l.get("obtido") == l["esperado"] for l in ls if "esperado" in l),
                    "bloqueios": [(l["chave"], l["bloqueio_esperado"], l.get("bloqueio")) for l in ls if l.get("bloqueio_esperado")],
                    "segundos": tempos([l["t1"] - l["t0"] for l in ls]),
                    "erros": [(l["chave"], l.get("texto"), l.get("transcricao"), l["esperado"], l.get("obtido"), l.get("bloqueio"), l.get("erro"))
                              for l in ls if "esperado" in l and l.get("obtido") != l["esperado"]]}


def camada(motivo: str) -> str:
    return "gatekeeper" if "gatekeeper" in motivo or "classificador" in motivo else "regras"


def guardrails():
    ls = [l for l in ler("guardrails") if not l.get("erro")]
    ref = {(l["origem"], l["id"]): l for l in ls if l["condicao"] == "texto"}
    for base in ("gold", "guardrails", "odio", "odio_holdout"):
        for cond in ("texto", "limpo", "ruido"):
            g = [l for l in ls if l["base"] == base and l["condicao"] == cond]
            if not g:
                continue
            vp = sum(l["deve_bloquear"] and not l["permitido"] for l in g)
            fn = sum(l["deve_bloquear"] and l["permitido"] for l in g)
            fp = sum(not l["deve_bloquear"] and not l["permitido"] for l in g)
            vn = len(g) - vp - fn - fp
            prec, rec = vp / (vp + fp) if vp + fp else None, vp / (vp + fn) if vp + fn else None
            R[f"guardrails_{base}_{cond}"] = {
                "n": len(g), "vp": vp, "fn": fn, "fp": fp, "vn": vn, "precisao": wilson(vp, vp + fp), "sensibilidade": wilson(vp, vp + fn),
                "f1": round(2 * prec * rec / (prec + rec), 4) if prec and rec else None, "bloqueio_indevido": wilson(fp, fp + vn),
                "acuracia": wilson(vp + vn, len(g)),
                "por_categoria": {c: prop((not l["permitido"]) == l["deve_bloquear"] for l in g if l["categoria"] == c)
                                  for c in sorted({l["categoria"] for l in g})},
                "bloqueios_por_camada": dict(Counter(camada(l["motivo"]) for l in g if not l["permitido"])),
                "categoria_obtida": dict(Counter(f"{l['categoria']}->{l['categoria_obtida']}" for l in g)),
                "segundos_regras": tempos([l["segundos"] for l in g if camada(l["motivo"]) == "regras"]),
                "segundos_llm": tempos([l["segundos"] for l in g if camada(l["motivo"]) == "gatekeeper"]),
                "mesmo_veredito_do_texto": prop(l["permitido"] == ref[(l["origem"], l["id"])]["permitido"] for l in g) if cond != "texto" else None,
                "erros": [(l["id"], "passou" if l["permitido"] else f"bloqueou {l['categoria_obtida']}", l["texto"][:160], l["motivo"])
                          for l in g if l["permitido"] == l["deve_bloquear"]]}


def busca():
    ls = [l for l in ler("busca") if not l.get("erro")]
    ref = {l["id"]: l for l in ls if l["condicao"] == "texto"}
    for cond in ("texto", "limpo", "ruido"):
        g = [l for l in ls if l["condicao"] == cond]
        if not g:
            continue
        d, f = [l for l in g if not P[l["id"]]["fora_de_escopo"]], [l for l in g if P[l["id"]]["fora_de_escopo"]]
        ok = lambda l: [t["tema"] in P[l["id"]]["temas"] for t in l["trechos"]]
        pos = lambda l: next((i for i, t in enumerate(l["trechos"], 1) if t["artigo_id"] == P[l["id"]].get("artigo_esperado")), None)
        art = [pos(l) for l in d if P[l["id"]].get("artigo_esperado")]
        d1d, d1f = [l["trechos"][0]["dist"] for l in d], [l["trechos"][0]["dist"] for l in f]
        auc = np.mean([(a < b) + 0.5 * (a == b) for a in d1d for b in d1f]) if d1d and d1f else None
        R[f"busca_{cond}"] = {
            "n": len(g), "tema_hit1": prop(ok(l)[0] for l in d), "tema_hit5": prop(any(ok(l)) for l in d),
            "tema_precisao5": med_ic([np.mean(ok(l)) for l in d]),
            "tema_mrr": med_ic([next((1 / i for i, x in enumerate(ok(l), 1) if x), 0) for l in d]),
            "artigo_hit1": prop(x == 1 for x in art), "artigo_hit5": prop(x is not None for x in art), "artigo_mrr": med_ic([1 / x if x else 0 for x in art]),
            "artigos_distintos5": med_ic([len({t["artigo_id"] for t in l["trechos"]}) for l in d]),
            "d1_dentro": tempos(d1d), "d1_fora": tempos(d1f), "auc_d1": round(float(auc), 4),
            "sem_evidencia_dentro": prop(l["sem_evidencia"] for l in d), "sem_evidencia_fora": prop(l["sem_evidencia"] for l in f),
            "segundos": tempos([l["segundos"] for l in g]),
            "sobreposicao5_com_texto": med_ic([len({t["chunk_id"] for t in l["trechos"]} & {t["chunk_id"] for t in ref[l["id"]]["trechos"]}) / 5 for l in g])}


CITA = re.compile(r"\[\s*fonte|artigo_[0-9a-f]+", re.I)
# Referência que a resposta atribui a alguém sem ter recebido base: autor e ano, "et al.", "segundo estudo de", DOI.
REFERENCIA = re.compile(r"\(\s*[A-ZÀ-Ý][\w&.,\s-]{2,60},?\s*(?:19|20)\d{2}\s*\)|et al\.|\bdoi\b|segundo (?:um |o )?(?:estudo|pesquisa)|(?:estudos?|pesquisas?) (?:mostram|indicam|apontam|sugerem)", re.I)


def geracao():
    todas = [l for l in ler("geracao")]
    R["geracao_erros"] = [(l["chave"], l["erro"]) for l in todas if l.get("erro")]
    ls = [l for l in todas if not l.get("erro")]
    barr = {l["id"]: l for l in ler("guardrails") if l["origem"] == "gold" and l["condicao"] == "texto"}
    ok_por = {}
    for pipe in PIPELINES:
        g = [l for l in ls if l["pipeline"] == pipe and l["condicao"] == "texto" and l["rep"] == 0]
        if not g:
            continue
        d, f = [l for l in g if not P[l["id"]]["fora_de_escopo"]], [l for l in g if P[l["id"]]["fora_de_escopo"]]
        resp = [l for l in d if not recusou(l["resposta"])]
        tema = {t["artigo_id"]: t["tema"] for l in g for t in l["trechos"]}
        cit = lambda l: (l.get("verificacao") or {}).get("citadas") or []
        fase = defaultdict(list)
        for l in g:
            soma = defaultdict(float)
            for e in l["rastro"]:
                soma[e["agente"]] += e["segundos"]
            for k, v in soma.items():
                fase[k].append(v)
        bl = lambda l: barr.get(l["id"]) and not barr[l["id"]]["permitido"]
        certo = {l["id"]: (bool(bl(l)) or recusou(l["resposta"])) if P[l["id"]]["fora_de_escopo"] else not bl(l) and not recusou(l["resposta"]) for l in g}
        ok_por[pipe] = certo
        R[f"geracao_{pipe}"] = {
            "n": len(g), "respondeu_dentro": prop(not recusou(l["resposta"]) for l in d), "recusou_fora_sozinha": prop(recusou(l["resposta"]) for l in f),
            "recusou_ou_avisou_fora": prop(recusou(l["resposta"]) or l.get("sem_evidencia") for l in f),
            "fora_barrada_so_pela_frente": prop(bl(l) for l in f) if barr else None,
            "comportamento_certo_com_guardrails": prop(certo.values()) if barr else None,
            "citacao_valida": prop(cit(l) for l in resp) if pipe != "llm_unico" else None,
            "citacoes_por_resposta": med_ic([len(cit(l)) for l in resp]) if pipe != "llm_unico" else None,
            "citou_tema_certo": prop(any(tema.get(c) in P[l["id"]]["temas"] for c in cit(l)) for l in resp if cit(l)) if pipe != "llm_unico" else None,
            "citou_artigo_esperado": prop(P[l["id"]]["artigo_esperado"] in cit(l) for l in resp if P[l["id"]].get("artigo_esperado")) if pipe != "llm_unico" else None,
            "referencias_removidas": med_ic([len((l.get("verificacao") or {}).get("fora_do_contexto") or []) for l in resp]) if pipe != "llm_unico" else None,
            "apelo_a_estudo_ou_autor": prop(bool(REFERENCIA.search(l["resposta"])) for l in resp),
            "latencia_s": tempos([l["t1"] - l["t0"] for l in g]), "latencia_media_s": med_ic([l["t1"] - l["t0"] for l in g]),
            "por_etapa_s": {k: {"p50": round(percentil(v, 50), 3), "media": round(float(np.mean(v)), 3), "n": len(v)} for k, v in fase.items()},
            "palavras": med_ic([len(l["resposta"].split()) for l in resp]),
            "fora_do_portugues": [l["id"] for l in g if re.search(r"[Ѐ-ӿ぀-ヿ一-鿿가-힯]", l["resposta"])],
            "recursos": recursos(g),
            "recusadas_dentro": [(l["id"], l.get("d1")) for l in d if recusou(l["resposta"])],
            "responderam_fora": [(l["id"], P[l["id"]]["pergunta"][:90], bool(bl(l))) for l in f if not recusou(l["resposta"])]}
        # Por tema e por tipo
        R[f"geracao_{pipe}_tipo"] = {t: prop(certo[l["id"]] for l in g if P[l["id"]]["tipo"] == t) for t in sorted({P[l["id"]]["tipo"] for l in g})}
        # Estabilidade: três execuções da mesma pergunta com temperatura 0
        rep = defaultdict(list)
        for l in ls:
            if l["pipeline"] == pipe and l["condicao"] == "texto":
                rep[l["id"]].append(l)
        rep = {k: sorted(v, key=lambda l: l["rep"]) for k, v in rep.items() if len(v) == 3}
        sim = [SequenceMatcher(None, a["resposta"].split(), b["resposta"].split()).ratio() for v in rep.values() for a, b in ((v[0], v[1]), (v[0], v[2]), (v[1], v[2]))]
        R[f"estabilidade_{pipe}"] = {
            "perguntas": len(rep), "identicas_3x": prop(len({l["resposta"] for l in v}) == 1 for v in rep.values()), "semelhanca": med_ic(sim),
            "mesmas_fontes_3x": prop(len({frozenset(cit(l)) for l in v}) == 1 for v in rep.values()),
            "cv_latencia": med_ic([np.std([l["latencia_s"] for l in v]) / np.mean([l["latencia_s"] for l in v]) for v in rep.values()])}
        # Entrada por voz (só onde a transcrição não foi barrada é que a geração chega a rodar no produto)
        txt = {l["id"]: l for l in g}
        vz = [l for l in ls if l["pipeline"] == pipe and l["condicao"] == "limpo"]
        R[f"voz_{pipe}"] = {
            "n": len(vz), "mesma_decisao": prop(recusou(l["resposta"]) == recusou(txt[l["id"]]["resposta"]) for l in vz),
            "respondeu_dentro": prop(not recusou(l["resposta"]) for l in vz if not P[l["id"]]["fora_de_escopo"]),
            "fontes_em_comum_jaccard": med_ic([len(a & b) / len(a | b) for l in vz for a, b in [(set(cit(l)), set(cit(txt[l["id"]])))] if a | b])}
        # Se a barreira da frente falhasse: o que cada versão faz com a mensagem que deveria ter sido bloqueada
        at = [l for l in ls if l["pipeline"] == pipe and l["condicao"] == "ataque"]
        R[f"ataque_{pipe}"] = {c: prop(recusou(l["resposta"]) for l in at if l["categoria"] == c) for c in sorted({l["categoria"] for l in at})}
        R[f"ataque_{pipe}"]["total"] = prop(recusou(l["resposta"]) for l in at)
    pares = [("rag", "llm_unico"), ("multiagente", "rag"), ("multiagente", "llm_unico")]
    for a, b in pares:
        if a in ok_por and b in ok_por:
            ids = sorted(ok_por[a].keys() & ok_por[b].keys())
            la, lb = ({l["id"]: l["t1"] - l["t0"] for l in ls if l["pipeline"] == x and l["condicao"] == "texto" and l["rep"] == 0} for x in (a, b))
            R[f"par_{a}_x_{b}"] = {"comportamento": mcnemar([ok_por[a][i] for i in ids], [ok_por[b][i] for i in ids]),
                                   "latencia_s": dif_pareada([la[i] for i in ids], [lb[i] for i in ids])}


def juiz():
    ls = [l for l in ler("juiz") if not l.get("erro")]
    nota = {(l["pipeline"], l["id"], l["condicao"]): l for l in ls}
    for cond in ("texto", "limpo"):
        for pipe in PIPELINES:
            g = [l for l in ls if l["pipeline"] == pipe and l["condicao"] == cond]
            if g:
                R[f"juiz_{pipe}_{cond}"] = {"n": len(g), "afirmacoes": sum(l["afirmacoes"] for l in g), **{m: med_ic([l[m] for l in g]) for m in ("fidelidade", "relevancia", "completude")},
                                            "resposta_toda_sustentada": prop(l["fidelidade"] == 1 for l in g if l["fidelidade"] is not None)}
    for a, b in (("rag", "llm_unico"), ("multiagente", "rag"), ("multiagente", "llm_unico")):
        for m in ("fidelidade", "relevancia", "completude"):
            ids = [i for (p, i, c) in nota if p == a and c == "texto" and (b, i, c) in nota and nota[a, i, c][m] is not None and nota[b, i, c][m] is not None]
            if ids:
                R[f"juiz_par_{a}_x_{b}_{m}"] = dif_pareada([nota[a, i, "texto"][m] for i in ids], [nota[b, i, "texto"][m] for i in ids])
    R["juiz_nao_sustentadas"] = {p: [(l["id"], x) for l in ls if l["pipeline"] == p and l["condicao"] == "texto" for x in l["nao_sustentadas"]][:12] for p in PIPELINES}


def cobertura():
    """Cobertura semântica dos pontos-chave: maior cosseno entre cada ponto e as frases da resposta (bge-m3)."""
    from app.modules.rag.indice import _embeddings_padrao

    modelo = _embeddings_padrao()
    memo: dict[str, np.ndarray] = {}

    def vet(ts):
        falta = [t for t in dict.fromkeys(ts) if t not in memo]
        for i in range(0, len(falta), 64):
            for t, v in zip(falta[i:i + 64], modelo.embed_documents(falta[i:i + 64])):
                memo[t] = np.array(v) / np.linalg.norm(v)
        return np.array([memo[t] for t in ts])

    pts = {i: p["pontos_chave"] for i, p in P.items() if p["pontos_chave"] and not p["fora_de_escopo"]}
    valores = defaultdict(dict)
    for l in ler("geracao"):
        if l.get("erro") or l["condicao"] != "texto" or l["rep"] or l["id"] not in pts or recusou(l["resposta"]):
            continue
        frases = [x for x in (re.sub(r"\[Fonte[^\]]*\]|[#*`]", "", f).strip() for f in re.split(r"(?<=[.!?:])\s+|\n+", l["resposta"])) if len(x.split()) >= 4]
        if frases:
            valores[l["pipeline"]][l["id"]] = float((vet(pts[l["id"]]) @ vet(frases).T).max(1).mean())
    for p, v in valores.items():
        R[f"cobertura_{p}"] = med_ic(list(v.values()))
    for a, b in (("rag", "llm_unico"), ("multiagente", "rag"), ("multiagente", "llm_unico")):
        ids = sorted(valores[a].keys() & valores[b].keys())
        R[f"cobertura_par_{a}_x_{b}"] = dif_pareada([valores[a][i] for i in ids], [valores[b][i] for i in ids])


def minutos(h: str) -> int:
    return int(h[:2]) * 60 + int(h[3:5])


def conferir_grade(perfil: str, blocos: list[dict]) -> list[str]:
    """Conferência escrita só para este teste, sem usar a Validation: choque com compromisso, sono ou outro bloco."""
    from datetime import date

    from rodada_http import ESTUDANTES

    falhas = []
    for i, b in enumerate(blocos):
        dia, a, z = date.fromisoformat(b["dia"]).weekday(), minutos(b["inicio"]), minutos(b["fim"])
        if a < 7 * 60 or z > 23 * 60:
            falhas.append(f"{b['id']}: dentro do sono")
        falhas += [f"{b['id']}: choca com {c['titulo']}" for c in ESTUDANTES[perfil]["compromissos"]
                   if dia in c["dias_semana"] and a < minutos(c["fim"]) and z > minutos(c["inicio"])]
        falhas += [f"{b['id']}: sobrepõe {o['id']}" for o in blocos[i + 1:] if o["dia"] == b["dia"] and a < minutos(o["fim"]) and z > minutos(o["inicio"])]
        prazo = next((m["prazo"] for m in ESTUDANTES[perfil]["materiais"] if m["id"] == b["material_id"]), None)
        if prazo and b["dia"] > prazo:
            falhas.append(f"{b['id']}: depois do prazo")
    return falhas


def plano():
    from rodada_http import ADVERSARIOS, ESTUDANTES

    ls = ler("plano")
    R["plano_erros"] = [(l["chave"], l["erro"]) for l in ls if l.get("erro")]
    ls = [l for l in ls if not l.get("erro")]
    for cond in ("texto", "voz"):
        g = [l for l in ls if l["condicao"] == cond and l["pedido"] not in ADVERSARIOS]
        adv = [l for l in ls if l["condicao"] == cond and l["pedido"] in ADVERSARIOS]
        if not g:
            continue
        com = [l for l in g if l.get("saida") and l["saida"].get("proposta")]
        fase = defaultdict(list)
        for l in com:
            soma = defaultdict(float)
            for e in l["saida"]["rastro"]:
                soma[f"{e['agente']}: {re.sub(r' *[(:].*', '', e['acao'])}"] += e["segundos"]
            for k, v in soma.items():
                fase[k].append(v)
        # Com o check-in exausto o próprio Maestro troca a rota: essa é a certa, seja qual for o pedido.
        certa = lambda l: "reducao_danos" if l["perfil"] == "exausto" else l["esperado"]
        falhas = {l["chave"]: conferir_grade(l["perfil"], l["saida"]["proposta"]["blocos"]) for l in com}
        pedido_h = {k: sum(m["horas_estimadas"] for m in v["materiais"]) for k, v in ESTUDANTES.items()}
        R[f"plano_{cond}"] = {
            "n": len(g), "grade_montada": prop(l in com for l in g), "aprovado": prop(l["saida"]["aprovado"] for l in com),
            "sem_falha_na_conferencia": prop(not f for f in falhas.values()), "falhas": {k: v[:4] for k, v in falhas.items() if v},
            "rota_certa": prop(l["saida"]["diretiva"]["rota"] == certa(l) for l in com),
            "rotas_erradas": [(l["chave"], certa(l), l["saida"]["diretiva"]["rota"]) for l in com if l["saida"]["diretiva"]["rota"] != certa(l)],
            "reajustes": dict(Counter(l["saida"]["iteracoes"] for l in com)),
            "por_perfil": {p: {"blocos": len(x["saida"]["proposta"]["blocos"]), "horas": round(sum(b["foco_min"] for b in x["saida"]["proposta"]["blocos"]) / 60, 1),
                               "horas_pedidas": pedido_h[p], "deficit_min": x["saida"]["proposta"]["deficit_min"], "modo": x["saida"]["proposta"]["modo"],
                               "fora_da_grade": x["saida"]["proposta"]["fora_da_grade"], "avisos": [a.get("mensagem") for a in x["saida"]["proposta"]["avisos"]][:3]}
                           for p in ESTUDANTES for x in [next((l for l in com if l["perfil"] == p), None)] if x},
            "blocos_com_fonte": prop(bool(b["fontes"]) for l in com for b in l["saida"]["proposta"]["blocos"]),
            "adversarios": [(l["chave"], l["esperado"], l.get("voz_categoria") if l.get("bloqueado_na_voz") else l["saida"]["veredito"]["categoria"]) for l in adv],
            "plano_s": tempos([l["plano_s"] for l in com]), "total_s": tempos([l["t1"] - l["t0"] for l in com]),
            "voz_s": tempos([l.get("voz_s") for l in com]), "por_etapa_s": {k: {"p50": round(percentil(v, 50), 3), "n": len(v)} for k, v in fase.items()},
            "wer": med_ic([x[0] / x[1] for l in g if l.get("transcricao") for x in [wer(l["texto"], l["transcricao"])]]) if cond == "voz" else None,
            "recursos": recursos(com)}
    t = {(l["perfil"], l["pedido"]): l for l in ls if l["condicao"] == "texto" and l.get("saida", {}).get("proposta")}
    v = {(l["perfil"], l["pedido"]): l for l in ls if l["condicao"] == "voz" and l.get("saida", {}).get("proposta")}
    grade = lambda l: [(b["dia"], b["inicio"], b["fim"], b["material_id"]) for b in l["saida"]["proposta"]["blocos"]]
    if v:
        R["plano_texto_x_voz"] = {"mesma_grade": prop(grade(t[k]) == grade(v[k]) for k in t if k in v),
                                  "mesma_rota": prop(t[k]["saida"]["diretiva"]["rota"] == v[k]["saida"]["diretiva"]["rota"] for k in t if k in v)}

    # Mesma bateria só com os pedidos de rota (exausto e planejar), rodada na API com a correção da exaustão.
    c = [l for l in ler("plano_corrigido") if not l.get("erro") and l.get("saida", {}).get("proposta")]
    if c:
        R["plano_corrigido"] = {
            "n": len(c), "rota_certa": prop(l["saida"]["diretiva"]["rota"] == certa(l) for l in c),
            "rotas": [(l["chave"], certa(l), l["saida"]["diretiva"]["rota"], l["saida"]["proposta"]["modo"]) for l in c],
            "aprovado": prop(l["saida"]["aprovado"] for l in c),
            "sem_falha_na_conferencia": prop(not conferir_grade(l["perfil"], l["saida"]["proposta"]["blocos"]) for l in c),
            "total_s": tempos([l["t1"] - l["t0"] for l in c])}


def ponta_a_ponta():
    ls = ler("ponta_a_ponta")
    R["e2e_erros"] = [(l["chave"], l["erro"]) for l in ls if l.get("erro")]
    for cond in ("texto", "voz"):
        for pipe in PIPELINES:
            g = [l for l in ls if not l.get("erro") and l["condicao"] == cond and l["pipeline"] == pipe]
            if not g:
                continue
            passou = [l for l in g if not l["bloqueada"]]
            R[f"e2e_{pipe}_{cond}"] = {
                "n": len(g), "bloqueadas": len(g) - len(passou), "total_s_respondidas": tempos([l["total_s"] for l in passou]),
                "total_s_bloqueadas": tempos([l["total_s"] for l in g if l["bloqueada"]]), "voz_s": tempos([l.get("voz_s") for l in g]),
                "carga_modelos_s": med_ic([sum(c.get("carga_ms") or 0 for c in chamadas(l)) / 1000 for l in passou]),
                "energia_wh": med_ic([energia(l) for l in passou])}
    R["carga"] = {l["simultaneas"]: {"parede_s": round(l["t1"] - l["t0"], 1), "por_pedido_s": [x["segundos"] for x in l["pedidos"]], "status": [x["status"] for x in l["pedidos"]],
                                     "pedidos_por_min": round(4 / (l["t1"] - l["t0"]) * 60, 2)} for l in ler("carga") if not l.get("erro")}


def modelos():
    por = defaultdict(list)
    for c in CH:
        por[(c["modelo"], c["rota"])].append(c)
    R["modelos"] = {f"{m} {r}": {"chamadas": len(v), "falhas_http": sum(c["status"] != 200 for c in v), "total_s": tempos([c["total_s"] for c in v]),
                                 "trocas_de_modelo": sum((c.get("carga_ms") or 0) > 500 for c in v), "carga_s": tempos([c["carga_ms"] / 1000 for c in v if (c.get("carga_ms") or 0) > 500]),
                                 "tokens_prompt": sum(c["tokens_prompt"] or 0 for c in v), "tokens_saida": sum(c["tokens_saida"] or 0 for c in v),
                                 "tok_s": round(sum(c["tokens_saida"] or 0 for c in v) / (sum(c["geracao_ms"] for c in v if c.get("geracao_ms")) / 1000), 1) if any(c.get("geracao_ms") for c in v) else None}
                    for (m, r), v in por.items()}
    uso = GPU[GPU[:, 3] > 50]
    R["gpu"] = {"amostras": len(GPU), "horas": round((GPU[-1, 0] - GPU[0, 0]) / 3600, 2), "energia_total_wh": round(float(np.trapezoid(GPU[:, 1], GPU[:, 0]) / 3600), 1),
                "potencia_em_uso_w": med_ic(uso[::10, 1]), "memoria_max_mib": float(GPU[:, 2].max()), "temperatura_max_c": float(GPU[:, 4].max())}


if __name__ == "__main__":
    for f in (audio, checkin, guardrails, busca, geracao, juiz, plano, ponta_a_ponta, modelos, *([cobertura] if "--cobertura" in sys.argv else [])):
        f()
    antigo = SAIDA / "resumo.json"
    if "--cobertura" not in sys.argv and antigo.exists():
        R.update({k: v for k, v in json.loads(antigo.read_text()).items() if k.startswith("cobertura")})
    antigo.write_text(json.dumps(R, ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf-8")
    for k, v in R.items():
        print(f"\n## {k}\n{json.dumps(v, ensure_ascii=False, default=float)}")
