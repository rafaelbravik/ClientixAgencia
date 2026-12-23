#!/usr/bin/env python3
"""A mão dos funcionários dentro do Clientix. Só biblioteca padrão.

    crm.py ferramentas <empresa>                          lista o que a chave dessa empresa pode fazer
    crm.py usar <empresa> <ferramenta> ['{json}'|@arq]    usa uma ferramenta do CRM
    crm.py rota <empresa> GET|POST|PATCH <caminho> [@arq] chama uma rota da API (ex.: criar proposta)
    crm.py nicho <cliente> <nicho>                        copia o pacote do nicho para a pasta implantacao/
    crm.py conferir <cliente>                             confere a pasta implantacao/ sem tocar no CRM
    crm.py montar <cliente>                               monta funil, memória, conhecimento, follow-up e agente (rascunho)
    crm.py testar <cliente> [--versao rascunho|publicada] faz as perguntas de testes.md e grava as respostas
    crm.py publicar <cliente> --aprovacao <id>            coloca o agente no ar, só com o "sim" do dono

<empresa> é "agencia" ou o apelido do cliente. A chave vem do cofre: CLIENTIX_TOKEN_AGENCIA,
CLIENTIX_TOKEN_IMOBILIARIA_EXEMPLO... O endereço vem de CLIENTIX_URL. DESKCOMM_* antigo continua aceito.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aprovacao  # noqa: E402

PASSOS = ("new", "contacted", "qualifying", "qualified", "negotiating", "won", "lost")  # os 7 que o CRM conhece
PROIBIDO = "PAROU: rota fora de /api/v1 ou de publicação. Agente só vai ao ar por `crm.py publicar`, com a autorização do dono."


def raiz():
    return Path(os.environ.get("AGENCIA_DIR", Path.home() / "agencia"))


def pasta(cliente):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", cliente):
        raise SystemExit(f"apelido de cliente inválido: {cliente!r} (use letras minúsculas, números e hífen)")
    return raiz() / "clientes" / cliente


def http(empresa, metodo, caminho, corpo=None):
    sufixo = empresa.upper().replace("-", "_")
    var, antiga = "CLIENTIX_TOKEN_" + sufixo, "DESKCOMM_TOKEN_" + sufixo
    token = os.environ.get(var) or os.environ.get(antiga)
    url = (os.environ.get("CLIENTIX_URL") or os.environ.get("DESKCOMM_URL", "")).rstrip("/")
    if not token or not url:
        raise SystemExit(f"falta {'CLIENTIX_URL' if not url else var} no ambiente; o dono guarda a chave com equipe.py guardar")
    req = urllib.request.Request(url + caminho, method=metodo,
                                 data=json.dumps(corpo).encode() if corpo is not None else None,
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                                          "Accept": "application/json, text/event-stream"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            texto = r.read().decode()
    except urllib.error.HTTPError as e:
        raise SystemExit(f"o CRM recusou {metodo} {caminho} ({e.code}): {e.read().decode(errors='replace')[:900]}")
    if texto.lstrip().startswith(("event:", "data:")):  # o MCP pode responder em fluxo
        texto = [linha[5:] for linha in texto.splitlines() if linha.startswith("data:")][-1]
    return json.loads(texto) if texto.strip() else {}


def rota(empresa, metodo, caminho, corpo=None):
    r = http(empresa, metodo, caminho, corpo)
    return r["data"] if isinstance(r, dict) and "data" in r else r


def mcp(empresa, metodo, params):
    r = http(empresa, "POST", "/api/mcp", {"jsonrpc": "2.0", "id": 1, "method": metodo, "params": params})
    if "error" in r:
        raise SystemExit(f"o CRM recusou: {r['error'].get('message')}")
    return r["result"]


def usar(empresa, ferramenta, args):
    r = mcp(empresa, "tools/call", {"name": ferramenta, "arguments": args})
    texto = "\n".join(c.get("text", "") for c in r.get("content", []))
    if r.get("isError"):
        raise SystemExit(f"{ferramenta} falhou: {texto[:900]}")
    try:
        dado = json.loads(texto)
    except ValueError:
        return texto
    if isinstance(dado, dict) and (dado.get("erro") or dado.get("error")):
        raise SystemExit(f"{ferramenta} recusou: {json.dumps(dado, ensure_ascii=False)[:900]}")
    return dado


# ---------- montagem do cliente ----------

def ler_implantacao(cliente):
    """Lê e confere a pasta implantacao/. Devolve tudo pronto ou para com a lista do que falta."""
    d, erros = pasta(cliente) / "implantacao", []
    obrig = ["funil.json", "memoria.md", "conhecimento.md", "prompt.md", "agente.json", "testes.md"]
    faltam = [n for n in obrig if not (d / n).is_file()]
    if faltam:
        raise SystemExit(f"faltam arquivos em {d}: {', '.join(faltam)}")
    t = {n: (d / n).read_text(encoding="utf-8") for n in obrig}
    fluxos = {p.name: p.read_text(encoding="utf-8") for p in sorted((d / "followups").glob("*.json"))}
    for nome, txt in {**t, **fluxos}.items():
        for lacuna in sorted(set(re.findall(r"<<.*?>>", txt, re.S))):
            erros.append(f"{nome}: lacuna sem preencher {lacuna}")
    funil, agente = json.loads(t["funil.json"]), json.loads(t["agente.json"])
    nomes = [e["nome"].casefold() for e in funil["etapas"]] + [funil["ganho"].casefold(), funil["perda"].casefold()]
    if len(set(nomes)) != len(nomes):
        erros.append("funil.json: há etapas com o mesmo nome")
    passos = [e["passo"] for e in funil["etapas"] if e.get("passo")]
    if len(set(passos)) != len(passos) or set(passos) - set(PASSOS[:5]):
        erros.append(f"funil.json: 'passo' não pode repetir e só pode ser um de {', '.join(PASSOS[:5])}")
    if len(funil["etapas"]) < 2:
        erros.append("funil.json: são necessárias ao menos 2 etapas antes do ganho")
    prompt = t["prompt.md"].strip()
    if not 10 <= len(prompt) <= 20000:
        erros.append(f"prompt.md: {len(prompt)} caracteres (o CRM aceita de 10 a 20.000)")
    if len(re.findall(r"^## Pergunta:", t["conhecimento.md"], re.M)) != len(re.findall(r"^## Resposta:", t["conhecimento.md"], re.M)):
        erros.append("conhecimento.md: cada '## Pergunta:' precisa de uma '## Resposta:'")
    if not perguntas(t["testes.md"]):
        erros.append("testes.md: nenhuma linha começando com '- '")
    if erros:
        raise SystemExit("a implantação não está pronta:\n- " + "\n- ".join(erros))
    return {"funil": funil, "agente": agente, "prompt": prompt, "memoria": t["memoria.md"],
            "conhecimento": t["conhecimento.md"], "fluxos": {n: json.loads(x) for n, x in fluxos.items()}}


def perguntas(texto):
    """Cada '- ' é uma conversa; ' >> ' separa as mensagens seguintes do cliente na mesma conversa."""
    return [[m.strip() for m in linha[2:].split(" >> ")] for linha in texto.splitlines() if linha.startswith("- ")]


def digital(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def montar_funil(cliente, funil):
    achar = lambda: next((p for p in rota(cliente, "GET", "/api/v1/pipelines") if p["name"] == funil["nome"]), None)
    p = achar()
    if not p:
        rota(cliente, "POST", "/api/v1/pipelines", {"name": funil["nome"]})
        p = achar()
    base = f"/api/v1/pipelines/{p['id']}/stages"
    desejadas = [(e["nome"], e.get("criterio"), e.get("horas"), "") for e in funil["etapas"]]
    desejadas += [(funil["ganho"], None, None, "is_won"), (funil["perda"], None, None, "is_lost")]
    nomes, anterior = {d[0] for d in desejadas}, None
    for nome, criterio, horas, papel in desejadas:
        vivas = rota(cliente, "GET", base)
        e = next((x for x in vivas if x["name"] == nome), None)
        if not e and papel:
            e = next(x for x in vivas if x[papel])
        if not e:  # reaproveita as etapas com que o funil nasce antes de criar outra
            e = next((x for x in vivas if not x["is_won"] and not x["is_lost"] and x["name"] not in nomes), None)
        if not e:
            rota(cliente, "POST", base, {"name": nome})
            e = next(x for x in rota(cliente, "GET", base) if x["name"] == nome)
        mudar = {"depois_de": anterior}
        if e["name"] != nome:
            mudar["name"] = nome
        if criterio:
            mudar["description"] = criterio
        if horas:
            mudar["expected_duration_hours"] = horas
        rota(cliente, "PATCH", f"{base}/{e['id']}", mudar)
        anterior = e["id"]
    ordem = [x["name"] for x in rota(cliente, "GET", base)]
    if [n for n in ordem if n in nomes] != [d[0] for d in desejadas]:
        raise SystemExit(f"o funil não ficou na ordem pedida: {ordem}")
    # sem este mapa a IA conversa, mas não consegue mover o cliente no quadro
    ids = {x["name"]: x["id"] for x in rota(cliente, "GET", base)}
    mapa = {passo: None for passo in PASSOS}
    mapa.update({e["passo"]: ids[e["nome"]] for e in funil["etapas"] if e.get("passo")}, won=ids[funil["ganho"]], lost=ids[funil["perda"]])
    http(cliente, "PUT", f"/api/v1/pipelines/{p['id']}/agent-mapping", {"mapeamento": mapa})
    sobra = [n for n in ordem if n not in nomes]
    print(f"funil '{funil['nome']}': {len(desejadas)} etapas na ordem" + (f"; sobraram {sobra} (remova na tela se não usar)" if sobra else ""))
    return p["id"]


def montar(cliente):
    imp = ler_implantacao(cliente)
    arq = pasta(cliente) / "implantacao" / "estado.json"
    est = json.loads(arq.read_text()) if arq.exists() else {}

    def guardar(**k):  # grava a cada peça: se cair no meio, a próxima rodada continua em vez de duplicar
        est.update(k)
        arq.write_text(json.dumps(est, ensure_ascii=False, indent=2))

    guardar(funil_id=montar_funil(cliente, imp["funil"]))

    if est.get("memoria") != digital(imp["memoria"]):
        rota(cliente, "POST", "/api/v1/ai/memory", {"content": imp["memoria"]})
        guardar(memoria=digital(imp["memoria"]))
    print("memória da empresa: ok")

    dg = digital(imp["conhecimento"])
    if est.get("conhecimento") != dg:
        r = rota(cliente, "POST", "/api/v1/ai/knowledge/sources",
                 {"source_type": "faq", "name": f"Perguntas frequentes {dg[:6]}", "markdown_blob": imp["conhecimento"]})
        guardar(conhecimento=dg, conhecimento_id=r["id"], indexa=r["indexacao_habilitada"])
    print("base de conhecimento: ok" if est["indexa"] else
          "base de conhecimento: GRAVADA, MAS O AGENTE NÃO VAI ACHAR NADA NELA: falta no CRM a chave de IA que indexa o material")

    fl = est.get("fluxos", {})
    for nome, fluxo in imp["fluxos"].items():
        if fl.get(nome, {}).get("digital") == digital(fluxo):
            continue
        r = rota(cliente, "POST", "/api/v1/ai/followup-flows/import", {"file": fluxo})
        fl[nome] = {"digital": digital(fluxo), "id": r["flow"]["id"], "pendencias": r.get("pendencias") or []}
        guardar(fluxos=fl)
    print(f"follow-ups: {len(fl)} em rascunho (o dono publica na tela: Agente de IA > Follow-ups)")
    for nome, f in fl.items():
        for x in f["pendencias"]:
            print(f"  pendência em {nome}: {json.dumps(x, ensure_ascii=False)[:300]}")

    canais = [c for c in usar(cliente, "crm_get_channel_status", {})["canais"] if c["status"] == "WORKING"]
    a = imp["agente"]
    versao = {"system_prompt": imp["prompt"], "provider": a["provedor"], "model": a["modelo"], "credential_id": None,
              "tool_ids": a["ferramentas"], "channel_session_id": canais[0]["id"] if len(canais) == 1 else None,
              "handoff_keywords": a["palavras_para_humano"], "split_messages": True, "split_max_chars": 400,
              "pipeline_ids": [est["funil_id"]], "knowledge_source_ids": [est["conhecimento_id"]],
              "followup": {"enabled": bool(fl), "flow_pointer_ids": [f["id"] for f in fl.values()]}}
    if est.get("versao_digital") != digital(versao):
        if est.get("agente_id"):
            v = rota(cliente, "POST", f"/api/v1/ai/agents/{est['agente_id']}/versions", versao)
        else:
            r = rota(cliente, "POST", "/api/v1/ai/agents", {"name": a["nome"], "version": versao})
            guardar(agente_id=r["agent"]["id"])
            v = r["version"]
        guardar(versao_digital=digital(versao), versao_id=v["id"], versao=v["version_number"], com_whatsapp=bool(versao["channel_session_id"]))
    print(f"agente '{a['nome']}': rascunho v{est['versao']}, ainda fora do ar")
    if not versao["channel_session_id"]:
        print(f"ATENÇÃO: {len(canais)} números conectados (preciso de exatamente 1). O dono lê o QR Code na tela e depois rode montar de novo.")


def testar(cliente, versao):
    est = json.loads((pasta(cliente) / "implantacao" / "estado.json").read_text())
    casos = perguntas((pasta(cliente) / "implantacao" / "testes.md").read_text(encoding="utf-8"))
    saida = [f"# Respostas do agente de {cliente}", "", f"Versão testada: {versao} (v{est['versao']} no rascunho) · "
             f"{datetime.datetime.now():%d/%m/%Y %H:%M}. Nada foi enviado a ninguém.", ""]
    for i, msgs in enumerate(casos, 1):
        hist = []
        saida.append(f"## Conversa {i}")
        for m in msgs:
            args = {"agent_id": est["agente_id"], "versao": versao, "mensagem": m}
            if hist:
                args["historico"] = hist
            r = usar(cliente, "crm_test_ai_agent_version", args)
            resp = r["resposta"]
            saida += [f"**Cliente:** {m}", "", f"**Agente:** {resp or '(sem texto)'}", "",
                      "<details><summary>retorno completo</summary>", "", "```json",
                      json.dumps(r, ensure_ascii=False, indent=1), "```", "</details>", ""]
            hist.append({"direction": "inbound", "body": m})
            if resp:
                hist.append({"direction": "outbound", "body": resp[:4000]})
        saida.append("")
    arq = pasta(cliente) / "respostas-do-teste.md"
    arq.write_text("\n".join(saida), encoding="utf-8")
    print(f"{len(casos)} conversas gravadas em {arq}")


def publicar(cliente, id_aprovacao):
    est = json.loads((pasta(cliente) / "implantacao" / "estado.json").read_text())
    aprovacao.exigir(f"publicar:{cliente}:v{est['versao']}", id_aprovacao)
    if not est.get("com_whatsapp"):
        raise SystemExit("PAROU: o agente está sem número de WhatsApp. O dono lê o QR Code e depois rode `crm.py montar` de novo.")
    r = usar(cliente, "crm_publish_ai_agent_version", {"agent_id": est["agente_id"], "versao": est["versao"]})
    print(json.dumps(r, ensure_ascii=False, indent=1))


def carregar(x):
    if not x:
        return None
    if not x.startswith("@"):
        return json.loads(x)
    arq = Path(x[1:]).resolve()
    if not arq.is_relative_to(raiz().resolve()):  # senão daria para mandar ao CRM um arquivo qualquer da máquina
        raise SystemExit(f"PAROU: só leio arquivo de dentro de {raiz()}")
    return json.loads(arq.read_text(encoding="utf-8"))


def copiar_nicho(cliente, nicho):
    origem, destino = Path(__file__).resolve().parent.parent / "nichos" / nicho, pasta(cliente) / "implantacao"
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", nicho) or not origem.is_dir():
        raise SystemExit(f"não há pacote pronto para {nicho!r}; use imobiliaria como molde")
    if destino.exists():
        raise SystemExit(f"{destino} já existe; nada foi sobrescrito")
    shutil.copytree(origem, destino)
    print(f"pacote {nicho} em {destino}: preencha cada <<lacuna>>")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("ferramentas").add_argument("empresa")
    u = s.add_parser("usar")
    u.add_argument("empresa"), u.add_argument("ferramenta"), u.add_argument("json", nargs="?")
    r = s.add_parser("rota")
    r.add_argument("empresa"), r.add_argument("metodo", choices=["GET", "POST", "PATCH"]), r.add_argument("caminho"), r.add_argument("json", nargs="?")
    for c in ("nicho", "conferir", "montar", "testar", "publicar"):
        x = s.add_parser(c)
        x.add_argument("cliente")
        if c == "nicho":
            x.add_argument("nicho")
        if c == "testar":
            x.add_argument("--versao", choices=["rascunho", "publicada"], default="rascunho")
        if c == "publicar":
            x.add_argument("--aprovacao")
    a = p.parse_args()
    if a.cmd == "ferramentas":
        for f in mcp(a.empresa, "tools/list", {})["tools"]:
            print(f"{f['name']}: {f.get('description', '')[:160]}")
    elif a.cmd == "usar":
        if a.ferramenta in ("crm_publish_ai_agent_version", "crm_rollback_ai_agent"):
            raise SystemExit(PROIBIDO)
        print(json.dumps(usar(a.empresa, a.ferramenta, carregar(a.json) or {}), ensure_ascii=False, indent=1))
    elif a.cmd == "rota":
        # só /api/v1, sem % nem "@": o MCP e um endereço disfarçado dariam a volta na trava ou levariam a chave para fora
        if not re.fullmatch(r"/api/v1/[\w/?&=.,-]+", a.caminho, re.A) or re.search(r"\.\.|publish|rollback", a.caminho, re.I):
            raise SystemExit(PROIBIDO)
        print(json.dumps(rota(a.empresa, a.metodo, a.caminho, carregar(a.json)), ensure_ascii=False, indent=1))
    elif a.cmd == "nicho":
        copiar_nicho(a.cliente, a.nicho)
    elif a.cmd == "conferir":
        ler_implantacao(a.cliente)
        print("implantação completa: pode montar")
    elif a.cmd == "montar":
        montar(a.cliente)
    elif a.cmd == "testar":
        testar(a.cliente, a.versao)
    else:
        publicar(a.cliente, a.aprovacao)


if __name__ == "__main__":
    main()
