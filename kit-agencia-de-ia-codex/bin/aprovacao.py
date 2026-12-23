#!/usr/bin/env python3
"""Pede e confere a autorização do dono no Paperclip.

    aprovacao.py pedir "publicar:imobiliaria-exemplo:v3" --titulo "..." --resumo "..." [--risco "..."]
    aprovacao.py ver <id>

A autorização vale para UMA ação escrita por extenso. Mudou a versão, o valor ou o vencimento, pede de novo.
"""
import argparse
import json
import os
import urllib.request


def _api(metodo, caminho, corpo=None):
    base = os.environ.get("PAPERCLIP_API_URL", "http://127.0.0.1:3100").rstrip("/")
    base = base if base.endswith("/api") else base + "/api"
    cab = {"Content-Type": "application/json"}
    if os.environ.get("PAPERCLIP_API_KEY"):
        cab["Authorization"] = "Bearer " + os.environ["PAPERCLIP_API_KEY"]
    if os.environ.get("PAPERCLIP_RUN_ID"):
        cab["X-Paperclip-Run-Id"] = os.environ["PAPERCLIP_RUN_ID"]
    req = urllib.request.Request(base + caminho, method=metodo, headers=cab,
                                 data=json.dumps(corpo).encode() if corpo is not None else None)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def pedir(acao, titulo, resumo, riscos=()):
    corpo = {"type": "request_board_approval",
             "payload": {"title": titulo, "summary": resumo, "recommendedAction": f"Autorizar: {acao}",
                         "risks": list(riscos), "acao": acao}}
    if os.environ.get("PAPERCLIP_AGENT_ID"):
        corpo["requestedByAgentId"] = os.environ["PAPERCLIP_AGENT_ID"]
    if os.environ.get("PAPERCLIP_TASK_ID"):
        corpo["issueIds"] = [os.environ["PAPERCLIP_TASK_ID"]]
    return _api("POST", f"/companies/{os.environ['PAPERCLIP_COMPANY_ID']}/approvals", corpo)


def exigir(acao, id_aprovacao):
    """Para o programa se o dono não autorizou exatamente esta ação."""
    if not id_aprovacao:
        raise SystemExit(f"PAROU: falta a autorização do dono. Rode: aprovacao.py pedir \"{acao}\" --titulo ... --resumo ...")
    ap = _api("GET", f"/approvals/{id_aprovacao}")
    if ap.get("status") != "approved":
        raise SystemExit(f"PAROU: a autorização {id_aprovacao} está '{ap.get('status')}', não aprovada.")
    if (ap.get("payload") or {}).get("acao") != acao:
        raise SystemExit(f"PAROU: a autorização {id_aprovacao} é para '{(ap.get('payload') or {}).get('acao')}', e não para '{acao}'.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("pedir")
    a.add_argument("acao")
    a.add_argument("--titulo", required=True)
    a.add_argument("--resumo", required=True)
    a.add_argument("--risco", action="append", default=[])
    v = s.add_parser("ver")
    v.add_argument("id")
    n = p.parse_args()
    r = pedir(n.acao, n.titulo, n.resumo, n.risco) if n.cmd == "pedir" else _api("GET", f"/approvals/{n.id}")
    print(json.dumps({"id": r["id"], "status": r["status"], "acao": (r.get("payload") or {}).get("acao")}, ensure_ascii=False))
