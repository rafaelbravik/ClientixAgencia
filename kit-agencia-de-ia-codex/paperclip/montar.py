#!/usr/bin/env python3
"""Gera o pacote importável do time (formato Agent Company do Paperclip) a partir de paperclip/fontes/.

    python3 paperclip/montar.py          # escreve paperclip/time-agencia-de-ia/
    python3 paperclip/montar.py --teste  # gera numa pasta temporária e confere o pacote

Fonte da verdade: fontes/<slug>.md (um papel) + fontes/_comum.md (colado em todos). Nunca edite o pacote gerado.
"""
import json
import re
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
FONTES = AQUI / "fontes"
ORDEM = [  # ordem da barra lateral = ordem da esteira
    "diretor", "comercial", "propostas", "financeiro", "onboarding", "implementador", "testador", "sucesso-do-cliente",
]
ENV = {  # nome: (padrão, portabilidade, descrição). As chaves NÃO entram aqui: vêm do cofre por equipe.py guardar
    "AGENCIA_KIT": ("/home/paperclip/kit-agencia-de-ia-codex", "system_dependent", "Pasta deste kit"),
    "AGENCIA_DIR": ("/home/paperclip/agencia", "system_dependent", "A agência: agencia.md e uma pasta por cliente"),
    "CLIENTIX_URL": ("https://crm.seudominio.com.br", "system_dependent", "Endereço do Clientix"),
}
CAMINHO = {f"${k}": ENV[k][0] for k in ("AGENCIA_KIT", "AGENCIA_DIR")}


COMPANY = {
    "name": "Agência de IA",
    "slug": "agencia-de-ia",
    "description": "Agência que vende, implanta e cuida de atendimento com IA no WhatsApp para negócios de um nicho. "
                   "1 dono e 8 funcionários de IA, do primeiro contato ao relatório semanal, operando o Clientix.",
}


def ler(arq):
    texto = arq.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", texto, re.S)
    if not m:
        raise SystemExit(f"{arq}: sem frontmatter")
    meta = {}
    for linha in m.group(1).splitlines():
        k, _, v = linha.partition(":")
        v = v.strip().strip('"')
        meta[k.strip()] = None if v == "null" else v
    for campo in ("name", "title", "role", "reportsTo", "capabilities"):
        if campo not in meta:
            raise SystemExit(f"{arq}: falta '{campo}' no frontmatter")
    return meta, m.group(2).strip()


def q(v):  # string JSON é YAML válido e escapa tudo
    return json.dumps(v, ensure_ascii=False)


def montar(destino):
    comum = (FONTES / "_comum.md").read_text(encoding="utf-8").strip()
    papeis = {s: ler(FONTES / f"{s}.md") for s in ORDEM}
    extras = {p.stem for p in FONTES.glob("*.md")} - set(ORDEM) - {"_comum"}
    if extras:
        raise SystemExit(f"papel em fontes/ fora da ORDEM: {sorted(extras)}")
    for s, (meta, _) in papeis.items():
        if meta["reportsTo"] and meta["reportsTo"] not in papeis:
            raise SystemExit(f"{s}: reportsTo '{meta['reportsTo']}' não existe")

    destino.mkdir(parents=True, exist_ok=True)
    (destino / "COMPANY.md").write_text(
        f"---\nname: {q(COMPANY['name'])}\ndescription: {q(COMPANY['description'])}\n"
        f"schema: \"agentcompanies/v1\"\nslug: {q(COMPANY['slug'])}\n---\n", encoding="utf-8")

    y = ['schema: "paperclip/v1"', "agents:"]
    for s, (meta, corpo) in papeis.items():
        pasta = destino / "agents" / s
        pasta.mkdir(parents=True, exist_ok=True)
        fm = f"---\nname: {q(meta['name'])}\ntitle: {q(meta['title'])}\n"
        if meta["reportsTo"]:
            fm += f"reportsTo: {q(meta['reportsTo'])}\n"
        texto = f"{fm}---\n\n{corpo}\n\n{comum}\n"
        texto = re.sub(r"`(crm|cobranca|aprovacao)\.py ", r"`python3 $AGENCIA_KIT/bin/\1.py ", texto)
        for var, caminho in CAMINHO.items():
            texto = texto.replace(var, caminho)
        (pasta / "AGENTS.md").write_text(texto, encoding="utf-8")
        y += [f"  {s}:", f"    role: {q(meta['role'])}", f"    capabilities: {q(meta['capabilities'])}",
              "    adapter:", "      type: \"codex_local\"", "      config:", "        engine: \"auto\"",
              f"        cwd: {q(ENV['AGENCIA_DIR'][0])}",
              "        dangerouslyBypassApprovalsAndSandbox: false",
              "    runtime:", "      heartbeat:", "        enabled: false", "        wakeOnDemand: true",
              "        maxConcurrentRuns: 1", "        skipTimerWhenNoActionableWork: true",
              "    permissions:", "      canCreateAgents: false",
              "    permissionGrants:"]
        y += [f"      - permissionKey: {q(k)}" for k in ("tasks:assign", "tasks:manage_active_checkouts", "tools:use")]
        y += ["    inputs:", "      env:"]
        for nome, (padrao, port, desc) in ENV.items():
            y += [f"        {nome}:", f"          description: {q(desc)}", "          kind: \"plain\"",
                  f"          default: {q(padrao)}", f"          portability: {q(port)}", "          requirement: \"optional\""]
    y += ["company:", "  requireBoardApprovalForNewAgents: true", "schemaVersion: 7", "sidebar:", "  agents:"]
    y += [f"    - {q(s)}" for s in ORDEM]
    (destino / ".paperclip.yaml").write_text("\n".join(y) + "\n", encoding="utf-8")

    linhas = "\n".join(f"| {m['name']} | {m['role']} | {m['reportsTo'] or '—'} | {m['title']} |" for m, _ in papeis.values())
    (destino / "README.md").write_text(
        f"# {COMPANY['name']}\n\n> {COMPANY['description']}\n\n"
        "Pacote [Agent Company](https://agentcompanies.io) do [Paperclip](https://paperclip.ing). Gerado por "
        "`paperclip/montar.py` a partir de `paperclip/fontes/` — edite as fontes, não este pacote.\n\n"
        "| Agente | Papel | Responde a | Faz |\n|---|---|---|---|\n" + linhas + "\n\n"
        "## Importar\n\n```bash\npaperclipai company import ./paperclip/time-agencia-de-ia --target new --yes\n```\n\n"
        "Depois de importar, siga o INSTALAR-COM-CODEX.md: caminhos, conexão OpenAI, cofre, rotinas e prova.\n", encoding="utf-8")
    return papeis


def teste():
    with tempfile.TemporaryDirectory() as d:
        papeis = montar(Path(d))
        agentes = sorted(p.name for p in (Path(d) / "agents").iterdir())
        assert agentes == sorted(ORDEM), agentes
        for s in ORDEM:
            txt = (Path(d) / "agents" / s / "AGENTS.md").read_text(encoding="utf-8")
            assert "## O contrato comum" in txt, s
            assert "$AGENCIA" not in txt, f"{s}: comando com variável é recusado"
        yml = (Path(d) / ".paperclip.yaml").read_text(encoding="utf-8")
        assert yml.count("type: \"codex_local\"") == len(ORDEM)
        assert "TOKEN" not in yml and "COBRANCA" not in yml  # chave nunca viaja no pacote
        assert yml.count("dangerouslyBypassApprovalsAndSandbox: false") == len(ORDEM)
        assert yml.count('engine: "auto"') == len(ORDEM)
        assert yml.count('cwd: "/home/paperclip/agencia"') == len(ORDEM)
        assert "extraArgs:" not in yml and "allowedTools" not in yml
        assert "connectionId" not in yml and "grantId" not in yml  # nada de conta de outra instalação
        topo = [s for s, (m, _) in papeis.items() if not m["reportsTo"]]
        assert topo == ["diretor"], topo
    print(f"teste OK: {len(ORDEM)} agentes, contrato comum em todos, um topo só, sem credencial embutida")


if __name__ == "__main__":
    if "--teste" in sys.argv:
        teste()
    else:
        montar(AQUI / "time-agencia-de-ia")
        print(f"pacote em {AQUI / 'time-agencia-de-ia'}")
