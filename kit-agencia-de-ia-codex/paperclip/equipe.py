#!/usr/bin/env python3
"""Liga o time importado à máquina e ao cofre do Paperclip. Roda com o usuário do Paperclip, pelo dono.

    equipe.py aplicar  --empresa <id> --clientix https://crm.seudominio.com.br   caminhos, Codex legado e orçamento
    equipe.py guardar  --empresa <id> NOME                               pede a chave escondida, guarda e entrega a quem usa
    equipe.py rotinas  --empresa <id>                                    cria as rotinas, todas desligadas
    equipe.py ligar    --empresa <id> [--rotinas]                        acorda o time (e as rotinas)
    equipe.py desligar --empresa <id>                                    pausa time e rotinas

Nomes de chave novos: CLIENTIX_TOKEN_AGENCIA, CLIENTIX_TOKEN_<CLIENTE> (ex.: CLIENTIX_TOKEN_IMOBILIARIA_EXEMPLO), COBRANCA_CHAVE.
Os nomes DESKCOMM_TOKEN_* antigos continuam aceitos para migração.
"""
import argparse
import getpass
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from montar import CAMINHO

KIT = Path(__file__).resolve().parent.parent
DA_AGENCIA = {"Comercial", "Propostas", "Onboarding", "Financeiro", "Sucesso do Cliente"}
DO_CLIENTE = {"Implementador", "Testador", "Sucesso do Cliente"}
ROTINAS = [  # (funcionário, título, horário, o que fazer)
    ("Comercial", "Passada no funil da agência", "0 9,14,17 * * 1-5",
     "Faça a passada no funil descrita na sua instrução. Nada para fazer? Diga em uma linha e encerre."),
    ("Onboarding", "Cobrar o que falta nos briefings", "30 9,15 * * 1-5",
     "Veja os clientes com briefing aberto, leia as respostas novas e peça só o que ainda falta."),
    ("Financeiro", "Conferir pagamentos", "0 10 * * 1-5",
     "Confira cada cobrança em aberto no provedor, atualize o STATUS.md e trate as pagas e as atrasadas."),
    ("Sucesso do Cliente", "Relatório semanal dos clientes", "0 8 * * 1",
     "Para cada cliente no ar, leia os atendimentos da semana e escreva o relatório."),
    ("Diretor", "Resumo do dia para o dono", "0 18 * * 1-5",
     "Escreva o resumo do dia: o que andou, o que espera o dono, o que travou. Máximo de 10 linhas."),
]


def quem_usa(nome):
    if nome == "COBRANCA_CHAVE":
        return {"Financeiro"}
    if nome in {"CLIENTIX_TOKEN_AGENCIA", "DESKCOMM_TOKEN_AGENCIA"}:
        return DA_AGENCIA
    if re.fullmatch(r"(?:CLIENTIX|DESKCOMM)_TOKEN_[A-Z0-9_]+", nome):
        return DO_CLIENTE
    raise SystemExit(f"nome de chave desconhecido: {nome}")


def pc(*args, env=None):
    r = subprocess.run(["paperclipai", *args, "--json"], capture_output=True, text=True, env={**os.environ, **(env or {})})
    if r.returncode:
        raise SystemExit(f"paperclipai {' '.join(args[:2])} falhou: {(r.stderr or r.stdout).strip()[-500:]}")
    return json.loads(r.stdout) if r.stdout.strip() else None


def agentes(empresa):
    a = pc("agent", "list", "-C", empresa)
    if not a:
        raise SystemExit("a empresa não tem funcionários; importe o time antes")
    return a


def mudar_env(ag, novos, command=None, codex=False):
    """Devolve a configuração inteira com as variáveis acrescentadas (mandar só um pedaço apagaria o resto)."""
    cfg = dict(ag["adapterConfig"])
    if not cfg.get("instructionsFilePath"):
        raise SystemExit(f"{ag['name']} está sem instrução carregada; reimporte o time")
    cfg["env"] = {**(cfg.get("env") or {}), **novos}
    if command:
        cfg["command"] = command
    payload = {"adapterConfig": cfg}
    if codex:
        # Importações podem escolher Paperclip Runner automaticamente. O pacote usa
        # recursos de codex_local, então fixa o runner legado e limpa flags do Claude.
        cfg["engine"] = "auto"
        cfg.pop("model", None)  # deixa o Codex CLI escolher um modelo autorizado na conta
        cfg.pop("extraArgs", None)  # --allowedTools é do Claude e não existe no Codex
        cfg.pop("dangerouslySkipPermissions", None)
        cfg.pop("command", None)  # usa o comando codex padrão do Paperclip
        cfg["dangerouslyBypassApprovalsAndSandbox"] = False
        payload["adapterType"] = "codex_local"
        payload["runner"] = "legacy"
    pc("agent", "update", ag["id"], "--payload-json", json.dumps(payload))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    for c in ("aplicar", "guardar", "rotinas", "ligar", "desligar"):
        x = s.add_parser(c)
        x.add_argument("--empresa", required=True)
        if c == "aplicar":
            x.add_argument("--clientix", "--crm", dest="crm", required=True)
            x.add_argument("--teto-dolares", type=int, default=0, help="teto mensal por funcionário; 0 = sem teto (IA por assinatura)")
        if c == "guardar":
            x.add_argument("nome")
        if c == "ligar":
            x.add_argument("--rotinas", action="store_true")
    a = p.parse_args()

    if a.cmd == "aplicar":
        codex = shutil.which("codex")
        if not codex:
            raise SystemExit("o comando `codex` não está disponível para este usuário; instale o Codex CLI antes")
        versao = subprocess.run([codex, "--version"], capture_output=True, text=True, check=False)
        if versao.returncode:
            raise SystemExit(f"não consegui consultar a versão do Codex CLI: {(versao.stderr or versao.stdout).strip()[-300:]}")
        pasta = CAMINHO["$AGENCIA_DIR"]
        if str(KIT) != CAMINHO["$AGENCIA_KIT"]:
            raise SystemExit(f"o kit está em {KIT}, mas as permissões do time valem para {CAMINHO['$AGENCIA_KIT']}; mova a pasta")
        (Path(pasta) / "clientes").mkdir(parents=True, exist_ok=True)
        env = {"AGENCIA_KIT": str(KIT), "AGENCIA_DIR": pasta, "CLIENTIX_URL": a.crm.rstrip("/")}
        for ag in agentes(a.empresa):
            mudar_env(ag, {k: {"type": "plain", "value": v} for k, v in env.items()}, codex=True)
            # sem isto, agente pago por assinatura nasce com o gasto "sem preço" bloqueado e trava a empresa
            pc("budget", "policy:upsert", "-C", a.empresa, "--payload-json",
               json.dumps({"scopeType": "agent", "scopeId": ag["id"], "amount": a.teto_dolares * 100, "unpricedUsagePolicy": "allow"}))
            print(f"{ag['name']}: Codex CLI {versao.stdout.strip()} encontrado; runner legado e sandbox configurados")

    elif a.cmd == "guardar":
        alvo = quem_usa(a.nome)
        valor = getpass.getpass(f"Cole {a.nome} (não aparece na tela): ").strip()
        if not valor:
            raise SystemExit("nada foi colado; nada mudou")
        ja = next((x for x in pc("secrets", "list", "-C", a.empresa) if x["name"] == a.nome), None)
        env = {"_VALOR": valor}
        if ja:
            pc("secrets", "rotate", ja["id"], "--value-env", "_VALOR", env=env)
        else:
            ja = pc("secrets", "create", "-C", a.empresa, "--name", a.nome, "--value-env", "_VALOR", env=env)
        for ag in agentes(a.empresa):
            if ag["name"] in alvo:
                mudar_env(ag, {a.nome: {"type": "secret_ref", "secretId": ja["id"], "version": "latest"}})
                print(f"{ag['name']}: recebeu {a.nome}")

    elif a.cmd == "rotinas":
        ids = {x["name"]: x["id"] for x in agentes(a.empresa)}
        tem = {r["title"] for r in pc("routine", "list", "-C", a.empresa)}
        for quem, titulo, cron, oque in ROTINAS:
            if titulo in tem:
                print(f"{titulo}: já existia")
                continue
            r = pc("routine", "create", "-C", a.empresa, "--payload-json", json.dumps(
                {"title": titulo, "description": oque, "assigneeAgentId": ids[quem], "status": "paused",
                 "concurrencyPolicy": "skip_if_active", "catchUpPolicy": "skip_missed"}))
            pc("routine", "trigger:create", r["id"], "--payload-json", json.dumps(
                {"kind": "schedule", "cronExpression": cron, "timezone": "America/Sao_Paulo"}))
            print(f"{titulo}: criada, desligada")

    else:
        ligar = a.cmd == "ligar"
        for ag in agentes(a.empresa):
            if (ag["status"] == "paused") == ligar:
                pc("agent", "resume" if ligar else "pause", ag["id"])
        print("time", "acordado" if ligar else "pausado")
        if not ligar or a.rotinas:
            nossas = {r[1] for r in ROTINAS}
            for r in pc("routine", "list", "-C", a.empresa):
                if r["title"] in nossas:
                    pc("routine", "update", r["id"], "--payload-json", json.dumps({"status": "active" if ligar else "paused"}))
            print("rotinas", "ligadas" if ligar else "desligadas")


if __name__ == "__main__":
    main()
