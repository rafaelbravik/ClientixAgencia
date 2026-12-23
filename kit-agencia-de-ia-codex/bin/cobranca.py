#!/usr/bin/env python3
"""Cobra o cliente da agência pelo Asaas ou pela Stripe. Só biblioteca padrão.

    cobranca.py criar <cliente> --valor 1500.00 --vencimento 2026-12-28 --descricao "Implantação" [--aprovacao <id>]
    cobranca.py conferir <cliente>            lê no provedor a situação de cada cobrança
    cobranca.py simular-pagamento <cliente>   paga a última cobrança de mentira (só com chave de teste)

A chave vem do cofre (COBRANCA_CHAVE) e ela mesma diz se é teste ou dinheiro real. Com chave real, criar
exige a autorização do dono para "cobrar:<cliente>:<centavos>:<vencimento>".
Os dados de quem paga ficam em clientes/<cliente>/ficha.json: nome, documento, email.
"""
import argparse
import datetime
import decimal
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aprovacao  # noqa: E402
from crm import pasta  # noqa: E402

# A documentação do Asaas lista as situações sem dizer quais são "paga"; estas três são a leitura deste kit.
PAGA_ASAAS = {"RECEIVED", "CONFIRMED", "RECEIVED_IN_CASH"}


def provedor(chave):
    """(provedor, é_teste) a partir do prefixo. Prefixo desconhecido para o programa."""
    for prefixo, r in {"$aact_hmlg_": ("asaas", True), "$aact_prod_": ("asaas", False),
                       "sk_test_": ("stripe", True), "rk_test_": ("stripe", True),
                       "sk_live_": ("stripe", False), "rk_live_": ("stripe", False)}.items():
        if chave.startswith(prefixo):
            return r
    raise SystemExit("COBRANCA_CHAVE ausente ou de tipo desconhecido (esperado Asaas $aact_... ou Stripe sk_/rk_...)")


def http(metodo, url, cab, dados=None):
    req = urllib.request.Request(url, method=metodo, data=dados, headers={"User-Agent": "kit-agencia-de-ia", **cab})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"o provedor recusou ({e.code}): {e.read().decode(errors='replace')[:600]}")


class Asaas:
    def __init__(self, chave, teste):
        self.base = "https://api-sandbox.asaas.com/v3" if teste else "https://api.asaas.com/v3"
        self.cab = {"access_token": chave, "Content-Type": "application/json"}

    def _(self, metodo, caminho, corpo=None):
        return http(metodo, self.base + caminho, self.cab, json.dumps(corpo).encode() if corpo is not None else None)

    def criar(self, ref, ficha, centavos, venc, desc):
        ja = self._("GET", "/payments?" + urllib.parse.urlencode({"externalReference": ref}))["data"]
        if ja:  # a mesma cobrança pedida duas vezes não vira duas
            return ja[0]["id"], ja[0]["invoiceUrl"]
        c = self._("POST", "/customers", {"name": ficha["nome"], "cpfCnpj": ficha["documento"], "email": ficha.get("email"),
                                          "notificationDisabled": True})
        p = self._("POST", "/payments", {"customer": c["id"], "billingType": "UNDEFINED", "value": centavos / 100,
                                         "dueDate": venc, "description": desc, "externalReference": ref})
        return p["id"], p["invoiceUrl"]

    def situacao(self, id_):
        s = self._("GET", f"/payments/{id_}")["status"]
        return "paga" if s in PAGA_ASAAS else "atrasada" if s == "OVERDUE" else "em aberto" if s == "PENDING" else s

    def simular(self, id_):
        self._("POST", f"/sandbox/payment/{id_}/confirm", {})


class Stripe:
    def __init__(self, chave, _teste):
        self.cab = {"Authorization": "Bearer " + chave, "Content-Type": "application/x-www-form-urlencoded"}

    def _(self, metodo, caminho, corpo=None, idem=None):
        return http(metodo, "https://api.stripe.com/v1" + caminho, {**self.cab, **({"Idempotency-Key": idem} if idem else {})},
                    urllib.parse.urlencode(corpo or {}).encode() if metodo == "POST" else None)

    def criar(self, ref, ficha, centavos, venc, desc):
        dias = (datetime.date.fromisoformat(venc) - datetime.date.today()).days
        c = self._("POST", "/customers", {"name": ficha["nome"], "email": ficha["email"]}, ref + "-c")
        f = self._("POST", "/invoices", {"customer": c["id"], "collection_method": "send_invoice", "days_until_due": max(dias, 0),
                                         "currency": "brl", "metadata[ref]": ref}, ref + "-f")
        self._("POST", "/invoiceitems", {"customer": c["id"], "invoice": f["id"], "amount": centavos, "currency": "brl",
                                         "description": desc}, ref + "-i")
        f = self._("POST", f"/invoices/{f['id']}/finalize", {}, ref + "-z")
        return f["id"], f["hosted_invoice_url"]

    def situacao(self, id_):
        f = self._("GET", f"/invoices/{id_}")
        atrasada = f["status"] == "open" and f.get("due_date") and f["due_date"] < datetime.datetime.now().timestamp()
        return {"paid": "paga", "open": "atrasada" if atrasada else "em aberto"}.get(f["status"], f["status"])

    def simular(self, id_):
        self._("POST", f"/invoices/{id_}/pay", {"paid_out_of_band": "true"})


def em_centavos(texto):
    v = decimal.Decimal(texto) * 100
    if v <= 0 or v != v.to_integral_value():
        raise SystemExit(f"valor inválido: {texto} (use 1500.00)")
    return int(v)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    for c in ("criar", "conferir", "simular-pagamento"):
        x = s.add_parser(c)
        x.add_argument("cliente")
        if c == "criar":
            x.add_argument("--valor", required=True), x.add_argument("--vencimento", required=True)
            x.add_argument("--descricao", required=True), x.add_argument("--aprovacao")
    a = p.parse_args()
    chave = os.environ.get("COBRANCA_CHAVE", "")
    nome, teste = provedor(chave)
    api = {"asaas": Asaas, "stripe": Stripe}[nome](chave, teste)
    arq = pasta(a.cliente) / "cobrancas.json"
    lista = json.loads(arq.read_text()) if arq.exists() else []

    if a.cmd == "criar":
        centavos, venc = em_centavos(a.valor), datetime.date.fromisoformat(a.vencimento).isoformat()
        if venc < datetime.date.today().isoformat():
            raise SystemExit(f"o vencimento {venc} já passou")
        if not teste:
            aprovacao.exigir(f"cobrar:{a.cliente}:{centavos}:{venc}", a.aprovacao)
        ficha = json.loads((pasta(a.cliente) / "ficha.json").read_text(encoding="utf-8"))
        ref = f"{a.cliente}-{centavos}-{venc}-{hashlib.sha256(a.descricao.encode()).hexdigest()[:6]}"
        id_, link = api.criar(ref, ficha, centavos, venc, a.descricao)
        if not any(c["id"] == id_ for c in lista):
            lista.append({"id": id_, "provedor": nome, "teste": teste, "centavos": centavos, "vencimento": venc,
                          "descricao": a.descricao, "link": link, "situacao": "em aberto"})
    else:
        if not lista:
            raise SystemExit(f"{a.cliente} não tem cobrança registrada")
        if a.cmd == "simular-pagamento":
            if not teste:
                raise SystemExit("PAROU: simular pagamento só existe com chave de teste")
            api.simular(lista[-1]["id"])
        for c in lista:
            c["situacao"] = api.situacao(c["id"])
    arq.write_text(json.dumps(lista, ensure_ascii=False, indent=2))
    for c in lista:
        print(f"{c['situacao']:<10} R$ {c['centavos'] / 100:.2f}  vence {c['vencimento']}  {c['descricao']}  "
              f"{'[TESTE] ' if c['teste'] else ''}{c['link']}")


if __name__ == "__main__":
    main()
