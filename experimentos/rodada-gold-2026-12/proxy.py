"""Proxy de medição entre a API e o Ollama: repassa tudo e grava uma linha JSON por chamada de modelo.

Mede sem tocar no código da API: tokens, carga do modelo, leitura do prompt, geração e tempo até o 1º byte.
    python proxy.py <destino.jsonl> [porta=11436] [ollama=127.0.0.1:11435]
"""
import http.client
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DESTINO = open(sys.argv[1], "a", encoding="utf-8")
PORTA = int(sys.argv[2]) if len(sys.argv) > 2 else 11436
OLLAMA = sys.argv[3] if len(sys.argv) > 3 else "127.0.0.1:11435"
TRAVA = threading.Lock()


def resumo(corpo: bytes) -> dict:
    """Última linha do streaming (ou o JSON único): é onde o Ollama põe as contagens."""
    linhas = [l for l in corpo.split(b"\n") if l.strip()]
    try:
        d = json.loads(corpo if len(linhas) != 1 and corpo.lstrip()[:1] == b"{" and b'"choices"' in corpo else linhas[-1])
    except (ValueError, IndexError):
        return {}
    uso = d.get("usage") or {}
    ms = lambda k: round(d[k] / 1e6, 2) if d.get(k) is not None else None
    return {"tokens_prompt": d.get("prompt_eval_count", uso.get("prompt_tokens")),
            "tokens_saida": d.get("eval_count", uso.get("completion_tokens")),
            "carga_ms": ms("load_duration"), "prompt_ms": ms("prompt_eval_duration"), "geracao_ms": ms("eval_duration"),
            "fim": d.get("done_reason") or next((c.get("finish_reason") for c in d.get("choices") or []), None)}


class Repassa(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _ir(self):
        n = int(self.headers.get("Content-Length") or 0)
        pedido = self.rfile.read(n) if n else b""
        inicio, primeiro = time.time(), None
        conexao = http.client.HTTPConnection(OLLAMA, timeout=900)
        conexao.request(self.command, self.path, pedido,
                        {k: v for k, v in self.headers.items() if k.lower() not in ("host", "connection")})
        r = conexao.getresponse()
        self.send_response(r.status)
        self.send_header("Content-Type", r.getheader("Content-Type") or "application/json")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        corpo = b""
        while bloco := r.read1(65536):
            primeiro = primeiro or time.time()
            corpo += bloco
            self.wfile.write(b"%x\r\n%s\r\n" % (len(bloco), bloco))
        self.wfile.write(b"0\r\n\r\n")
        conexao.close()
        if self.command == "POST":
            fim = time.time()
            try:
                modelo = json.loads(pedido).get("model")
            except ValueError:
                modelo = None
            linha = {"inicio": inicio, "fim_s": fim, "rota": self.path, "modelo": modelo, "status": r.status,
                     "primeiro_byte_s": round((primeiro or fim) - inicio, 4), "total_s": round(fim - inicio, 4), **resumo(corpo)}
            with TRAVA:
                DESTINO.write(json.dumps(linha) + "\n")
                DESTINO.flush()

    do_GET = do_POST = do_HEAD = _ir

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORTA), Repassa).serve_forever()
