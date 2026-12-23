#!/usr/bin/env python3
"""Confere o kit sem internet, sem chave e sem CRM de verdade:  python3 teste.py

Sobe um CRM e um provedor de mentira com as regras que importam (etapa nasce no fim, um ganho e uma perda, nome de
material único, publicar só com versão) e passa a Imobiliária Exemplo pela esteira.
"""
import http.server
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import uuid
from pathlib import Path

KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT / "bin"))
sys.dont_write_bytecode = True
import cobranca  # noqa: E402
import crm  # noqa: E402

B = {"funis": [], "etapas": {}, "materiais": [], "versoes": [], "publicada": None, "fluxos": 0, "memorias": 0, "mapa": None, "whats": []}
APROV = {}


def novo():
    return str(uuid.uuid4())


class Falso(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def _r(self, dado, cod=200, envelope=True):
        corpo = json.dumps({"data": dado} if envelope else dado).encode()
        self.send_response(cod)
        self.end_headers()
        self.wfile.write(corpo)

    def _faz(self):
        n = int(self.headers.get("content-length") or 0)
        c, cam, m = json.loads(self.rfile.read(n) or b"{}"), self.path, self.command
        if cam.startswith("/api/approvals/"):
            return self._r(APROV[cam.rsplit("/", 1)[1]], envelope=False)
        assert self.headers["Authorization"] == "Bearer dsk_teste"
        if cam == "/api/mcp":
            return self._mcp(c["params"]["name"], c["params"]["arguments"])
        if cam == "/api/v1/pipelines":
            if m == "POST":
                p = {"id": novo(), "name": c["name"]}
                B["funis"].append(p)
                B["etapas"][p["id"]] = [{"id": novo(), "name": x, "is_won": x == "Ganho", "is_lost": x == "Perdido"}
                                        for x in ("Novo", "Em andamento", "Ganho", "Perdido")]
            return self._r(B["funis"])
        if r := re.fullmatch(r"/api/v1/pipelines/([^/]+)/agent-mapping", cam):
            assert m == "PUT" and set(c["mapeamento"]) == set(crm.PASSOS)
            B["mapa"] = c["mapeamento"]
            return self._r({})
        if r := re.fullmatch(r"/api/v1/pipelines/([^/]+)/stages(?:/(.+))?", cam):
            et = B["etapas"][r[1]]
            if m == "POST":
                if any(e["name"].casefold() == c["name"].casefold() for e in et):
                    return self._r("nome repetido", 422)
                et.append({"id": novo(), "name": c["name"], "is_won": False, "is_lost": False})
            if m == "PATCH":
                e = next(x for x in et if x["id"] == r[2])
                e["name"] = c.get("name", e["name"])
                et.remove(e)
                et.insert(0 if c["depois_de"] is None else [x["id"] for x in et].index(c["depois_de"]) + 1, e)
            return self._r(et)
        if cam == "/api/v1/ai/memory":
            B["memorias"] += 1
            return self._r({"version_number": B["memorias"]})
        if cam == "/api/v1/ai/knowledge/sources":
            if c["name"] in B["materiais"]:
                return self._r("nome em uso", 409)
            B["materiais"].append(c["name"])
            return self._r({"id": novo(), "items_count": 10, "indexacao_habilitada": True}, 201)
        if cam == "/api/v1/ai/followup-flows/import":
            B["fluxos"] += 1
            return self._r({"flow": {"id": novo()}, "pendencias": []}, 201)
        if re.fullmatch(r"/api/v1/ai/agents(/[^/]+/versions)?", cam):
            v = {"id": novo(), "version_number": len(B["versoes"]) + 1}
            B["versoes"].append(c.get("version", c))
            return self._r({"agent": {"id": novo()}, "version": v} if "version" in c else v, 201)
        self._r(f"rota desconhecida {m} {cam}", 404)

    def _mcp(self, nome, a):
        dado = {"crm_get_channel_status": lambda: {"canais": B["whats"]},
                "crm_test_ai_agent_version": lambda: {"resposta": f"resposta a: {a['mensagem']}", "ferramentas_chamadas": []},
                "crm_publish_ai_agent_version": lambda: B.update(publicada=a["versao"]) or {"publicada": a["versao"]}}[nome]()
        corpo = json.dumps({"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": json.dumps(dado)}]}})
        self.send_response(200)
        self.end_headers()
        self.wfile.write(f"event: message\ndata: {corpo}\n\n".encode())  # o CRM pode responder em fluxo

    do_GET = do_POST = do_PATCH = do_PUT = _faz


def para(f, *a):
    """Espera que a chamada pare com uma explicação; devolve a explicação."""
    try:
        f(*a)
    except SystemExit as e:
        return str(e)
    raise AssertionError(f"{f.__name__} deveria ter parado")


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Falso)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url, cli = f"http://127.0.0.1:{srv.server_port}", "imobiliaria-exemplo"
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(AGENCIA_DIR=tmp, CLIENTIX_URL=url, CLIENTIX_TOKEN_IMOBILIARIA_EXEMPLO="dsk_teste", PAPERCLIP_API_URL=url)
        imp = Path(tmp) / "clientes" / cli / "implantacao"
        shutil.copytree(KIT / "nichos" / "imobiliaria", imp)

        assert "lacuna sem preencher" in para(crm.montar, cli) and not B["funis"], "montou com lacuna aberta"
        for p in imp.glob("*.*"):
            p.write_text(re.sub(r"<<.*?>>", "preenchido", p.read_text(encoding="utf-8"), flags=re.S), encoding="utf-8")

        crm.montar(cli)
        est = json.loads((imp / "estado.json").read_text())
        nomes = [e["name"] for e in B["etapas"][est["funil_id"]]]
        funil = json.loads((imp / "funil.json").read_text(encoding="utf-8"))
        assert nomes == [e["nome"] for e in funil["etapas"]] + [funil["ganho"], funil["perda"]], nomes
        assert all(B["mapa"].values()), B["mapa"]
        assert not est["com_whatsapp"] and B["publicada"] is None

        antes = json.dumps(B)
        crm.montar(cli)
        assert json.dumps(B) == antes, "montar duas vezes criou coisa em dobro"

        B["whats"] = [{"id": novo(), "status": "WORKING"}]
        crm.montar(cli)
        est = json.loads((imp / "estado.json").read_text())
        assert est["versao"] == 2 and est["com_whatsapp"] and len(B["materiais"]) == 1

        crm.testar(cli, "rascunho")
        assert "resposta a: até 2 mil com condomínio" in (imp.parent / "respostas-do-teste.md").read_text(encoding="utf-8")

        # publicar: sem autorização, pendente, de outra versão, e por fim a certa
        assert "falta a autorização" in para(crm.publicar, cli, None)
        APROV.update(a={"status": "pending", "payload": {"acao": f"publicar:{cli}:v2"}},
                     b={"status": "approved", "payload": {"acao": f"publicar:{cli}:v1"}},
                     c={"status": "approved", "payload": {"acao": f"publicar:{cli}:v2"}})
        assert "não aprovada" in para(crm.publicar, cli, "a")
        assert "e não para" in para(crm.publicar, cli, "b") and B["publicada"] is None
        crm.publicar(cli, "c")
        assert B["publicada"] == 2

        for args in (["usar", cli, "crm_publish_ai_agent_version", "{}"], ["rota", cli, "POST", "/api/v1/ai/agents/x/publish"],
                     ["rota", cli, "POST", "/api/v1/ai/agents/x/%70ublish"], ["rota", cli, "POST", "/api/mcp", "{}"],
                     ["rota", cli, "GET", "@outro.exemplo/api/v1/x"], ["rota", cli, "GET", "/api/v1/../mcp"]):
            sys.argv = ["crm.py", *args]
            assert para(crm.main) == crm.PROIBIDO

        assert "só leio arquivo" in para(crm.carregar, "@/etc/hosts")
        assert "já existe" in para(crm.copiar_nicho, cli, "imobiliaria")
        crm.copiar_nicho("outro-cliente", "imobiliaria")

        # cobrança: o prefixo da chave decide; dinheiro real não anda sem autorização
        assert cobranca.provedor("$aact_hmlg_x") == ("asaas", True) and cobranca.provedor("sk_live_x") == ("stripe", False)
        para(cobranca.provedor, "qualquer")
        assert cobranca.em_centavos("1500.10") == 150010
        para(cobranca.em_centavos, "-1")
        os.environ["COBRANCA_CHAVE"] = "$aact_prod_x"
        sys.argv = ["cobranca.py", "criar", cli, "--valor", "2000", "--vencimento", "2099-01-10", "--descricao", "x"]
        assert "falta a autorização" in para(cobranca.main)
        assert "inválido" in para(crm.pasta, "../outro")
    print("\nKIT OK: montagem, repetição sem duplicar, teste, publicação só com autorização e trava de dinheiro real")


if __name__ == "__main__":
    main()
