"use client";
import Link from "next/link";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
import { useTelefoneExemplo } from "@/hooks/contacts/useTelefoneExemplo";
import { useT } from "@/hooks/i18n/useT";
import { apiClient } from "@/lib/api/client";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { ChannelAiAccess } from "./ChannelAiAccess";

const path = "/api/v1/channels/conta-pessoal";
type State = { configured: boolean; sessions: { id: string; name: string; status: string }[] };
type Step = { step: "sign_in" | "check_password"; challenge: string };
export function ContaPessoal({ admin }: { admin: boolean }) {
  const t = useT();
  const telefoneExemplo = useTelefoneExemplo();
  const { data, isError, refetch } = useQuery({
    queryKey: ["conta-pessoal"],
    queryFn: async () => (await apiClient.get<{ data: State }>(path)).data,
    refetchInterval: 15000,
  });
  const [phone, setPhone] = useState("");
  const [value, setValue] = useState("");
  const [step, setStep] = useState<Step | null>(null);
  const [busy, setBusy] = useState(false);
  const password = step?.step === "check_password";
  const number = phone.replace(/[ ()-]/g, "");
  const valid = step
    ? password
      ? !!value
      : /^\d{4,8}$/.test(value)
    : /^\+[1-9]\d{7,14}$/.test(number);
  function reset() {
    setStep(null);
    setValue("");
  }
  async function submit() {
    if (busy || !valid) return;
    setBusy(true);
    try {
      const body = step
        ? {
            action: step.step,
            challenge: step.challenge,
            ...(password ? { password: value } : { code: value }),
          }
        : { action: "send_code", phone: number };
      const { data: result } = await apiClient.post<{ data: Step | { step: "connected" } }>(
        path + "/auth",
        body,
      );
      if (result.step === "connected") {
        reset();
        setPhone("");
        toast.success(t("Conta vinculada. Aguardando conexão."));
        await refetch();
      } else setStep(result);
    } catch (error) {
      toast.error(error instanceof Error ? t(error.message) : t("Não foi possível conectar."));
    } finally {
      setValue("");
      setBusy(false);
    }
  }
  async function disconnect(id: string) {
    if (
      !window.confirm(
        t(
          "Desconectar esta conta do Inbox? Para revogar a sessão também no aplicativo, acesse Configurações → Dispositivos.",
        ),
      )
    )
      return;
    setBusy(true);
    try {
      await apiClient.delete("/api/v1/channel-sessions/" + id);
      await refetch();
      toast.success(t("Conta desconectada."));
    } catch (error) {
      toast.error(error instanceof Error ? t(error.message) : t("Falha ao desconectar."));
    } finally {
      setBusy(false);
    }
  }
  return (
    <Card className="flex flex-col gap-4 p-4">
      <div>
        <h3 className="text-sm font-semibold">{t("Conectar uma conta por telefone")}</h3>
        <p className="mt-1 text-xs text-muted-foreground">
          {t(
            "Use uma conta de atendimento. As novas mensagens privadas ficarão disponíveis para a equipe no Inbox. Grupos e histórico anterior não são importados.",
          )}
        </p>
      </div>
      {data?.sessions.map((s) => (
        <div key={s.id} className="space-y-3 border-t pt-3">
          <div className="flex flex-wrap items-center gap-3">
            <span className="text-sm font-medium">{s.name}</span>
            <Badge variant="outline">
              {t(
                s.status === "WORKING"
                  ? "Conectado"
                  : s.status === "STARTING"
                    ? "Conectando…"
                    : "Verifique a conexão",
              )}
            </Badge>
            <Button size="sm" variant="outline" disabled={busy} onClick={() => disconnect(s.id)}>
              {t("Desconectar")}
            </Button>
          </div>
          <ChannelAiAccess channelId={s.id} phoneTesting={false} />
        </div>
      ))}
      {isError ? (
        <Button variant="outline" onClick={() => refetch()}>
          {t("Tentar carregar novamente")}
        </Button>
      ) : !data ? (
        <p>{t("Carregando…")}</p>
      ) : (
        <>
          {!data.configured && (
            <div className="rounded-lg bg-muted/60 p-3 text-sm">
              <p>
                {t(
                  "Para liberar o login por telefone, o administrador da plataforma precisa cadastrar um API ID e um API Hash válidos.",
                )}
              </p>
              {admin && (
                <Link
                  className="mt-2 inline-block font-medium underline"
                  href="/admin/configuracao#integracao"
                >
                  {t("Configurar credenciais da instalação")}
                </Link>
              )}
            </div>
          )}
          <form
            className="flex max-w-lg flex-col gap-3"
            onSubmit={(e) => {
              e.preventDefault();
              void submit();
            }}
          >
            <Label htmlFor="account-phone">{t("Telefone com código do país")}</Label>
            <Input
              id="account-phone"
              type="tel"
              autoComplete="tel"
              placeholder={telefoneExemplo}
              disabled={busy || !!step || !data.configured}
              maxLength={24}
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
            />
            {step && (
              <>
                <Label htmlFor="account-confirm">
                  {t(
                    password
                      ? "Senha de verificação em duas etapas"
                      : "Código recebido no aplicativo ou por SMS",
                  )}
                </Label>
                <Input
                  key={step.step}
                  id="account-confirm"
                  type={password ? "password" : "text"}
                  inputMode={password ? "text" : "numeric"}
                  autoComplete={password ? "off" : "one-time-code"}
                  maxLength={password ? 256 : 8}
                  disabled={busy}
                  value={value}
                  onChange={(e) => setValue(e.target.value)}
                />
              </>
            )}
            <div className="flex flex-wrap gap-2">
              <Button type="submit" disabled={!data.configured || !valid || busy}>
                {t(
                  busy
                    ? "Aguarde…"
                    : !step
                      ? "Enviar código"
                      : password
                        ? "Confirmar senha"
                        : "Confirmar código",
                )}
              </Button>
              {step && (
                <Button type="button" variant="outline" disabled={busy} onClick={reset}>
                  {t("Recomeçar")}
                </Button>
              )}
            </div>
          </form>
        </>
      )}
    </Card>
  );
}
