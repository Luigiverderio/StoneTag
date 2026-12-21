import {
  AlertCircle,
  CheckCircle2,
  CreditCard,
  Download,
  FolderOpen,
  ImagePlus,
  Loader2,
  LogOut,
  RefreshCw,
  Settings,
  ShieldCheck,
  UploadCloud
} from "lucide-react";
import { FormEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";

import { checkHealth, getMe, getSubscription, getVersion, login } from "./api";
import stoneTagLogo from "./assets/stonetag-logo.png";
import {
  defaultOutputDir,
  getInstalledAppVersion,
  openExternalUrl,
  openOutputDir,
  processImagesWithWorker,
  selectImages,
  selectOutputDir
} from "./desktopCommands";
import type { WorkerEvent } from "./desktopCommands";
import type { LogEntry, Subscription, User, VersionInfo } from "./types";

type PageKey = "process" | "subscription" | "settings";

type Session = {
  token: string;
  user: User;
  subscription: Subscription;
};

type UpdateState = {
  installedVersion: string;
  latestVersion: string;
  minimumVersion: string;
  downloadUrl: string;
  updateAvailable: boolean;
  updateRequired: boolean;
};

const pageLabels: Record<PageKey, string> = {
  process: "Processar",
  subscription: "Assinatura",
  settings: "Configuracoes"
};

const subscriptionStatusLabels: Record<string, string> = {
  active: "Ativo",
  trialing: "Em teste",
  past_due: "Atrasado",
  canceled: "Cancelado",
  incomplete: "Incompleto",
  paused: "Pausado",
  unpaid: "Nao pago"
};

function translateSubscriptionStatus(status: string) {
  if (!status) {
    return status;
  }
  return subscriptionStatusLabels[status.toLowerCase()] ?? status;
}

function parseVersion(version: string) {
  return version
    .split(/[^\d]+/)
    .filter(Boolean)
    .map((part) => Number(part));
}

function compareVersions(current: string, target: string) {
  if (current === "dev") {
    return 0;
  }

  const currentParts = parseVersion(current);
  const targetParts = parseVersion(target);
  const length = Math.max(currentParts.length, targetParts.length);

  if (length === 0) {
    return 0;
  }

  for (let index = 0; index < length; index += 1) {
    const currentPart = currentParts[index] ?? 0;
    const targetPart = targetParts[index] ?? 0;
    if (currentPart > targetPart) {
      return 1;
    }
    if (currentPart < targetPart) {
      return -1;
    }
  }

  return 0;
}

function buildUpdateState(version: VersionInfo | undefined, installedVersion: string): UpdateState | undefined {
  if (!version) {
    return undefined;
  }

  return {
    installedVersion,
    latestVersion: version.latest_version,
    minimumVersion: version.minimum_version,
    downloadUrl: version.download_url,
    updateAvailable: compareVersions(installedVersion, version.latest_version) < 0,
    updateRequired: compareVersions(installedVersion, version.minimum_version) < 0
  };
}

async function openUpdateDownload(downloadUrl: string) {
  if (!downloadUrl) {
    return;
  }
  await openExternalUrl(downloadUrl);
}

function timeNow() {
  return new Intl.DateTimeFormat("pt-BR", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit"
  }).format(new Date());
}

function fileNameFromPath(path: string) {
  return path.split(/[\\/]/).pop() || path;
}

function usagePercent(subscription: Subscription) {
  if (subscription.monthly_image_limit <= 0) {
    return 0;
  }
  return Math.min(100, Math.round((subscription.used_images / subscription.monthly_image_limit) * 100));
}

function Badge({ children, kind }: { children: React.ReactNode; kind: "success" | "plan" | "neutral" }) {
  return <span className={`badge badge-${kind}`}>{children}</span>;
}

function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <section className={`card ${className}`}>{children}</section>;
}

function SidebarButton({
  icon,
  label,
  active,
  onClick
}: {
  icon: React.ReactNode;
  label: string;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button className={`sidebar-button ${active ? "active" : ""}`} onClick={onClick} type="button">
      {icon}
      <span>{label}</span>
    </button>
  );
}

function UpdateBanner({ updateState }: { updateState?: UpdateState }) {
  if (!updateState?.updateAvailable || updateState.updateRequired) {
    return null;
  }

  return (
    <div className="update-banner">
      <div>
        <strong>Atualizacao disponivel</strong>
        <span>
          Versao instalada {updateState.installedVersion}. Nova versao {updateState.latestVersion}.
        </span>
      </div>
      <button className="secondary-button compact" type="button" onClick={() => openUpdateDownload(updateState.downloadUrl)}>
        <Download size={18} />
        Baixar
      </button>
    </div>
  );
}

function RequiredUpdateScreen({ updateState }: { updateState: UpdateState }) {
  return (
    <main className="update-screen">
      <section className="update-card">
        <div className="login-card-brand">
          <div className="login-card-logo">
            <img src={stoneTagLogo} alt="" />
          </div>
          <strong>StoneTag</strong>
        </div>

        <div>
          <p className="eyebrow">Atualizacao obrigatoria</p>
          <h1>Instale a versao mais recente para continuar.</h1>
          <p>
            Esta versao instalada ({updateState.installedVersion}) esta abaixo da versao minima permitida (
            {updateState.minimumVersion}).
          </p>
        </div>

        <button className="primary-button" type="button" onClick={() => openUpdateDownload(updateState.downloadUrl)}>
          <Download size={20} />
          Baixar atualizacao
        </button>
      </section>
    </main>
  );
}

function LoginPage({ onLogin, updateState }: { onLogin: (session: Session) => void; updateState?: UpdateState }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  // "warming" = 60-second startup window; "ready" = normal operation
  const [phase, setPhase] = useState<"warming" | "ready">("warming");
  const [serverOnline, setServerOnline] = useState<boolean | null>(null);
  const phaseRef = useRef<"warming" | "ready">("warming");
  phaseRef.current = phase;

  // Credentials submitted while still warming up — execute once warmup ends
  const [pendingCreds, setPendingCreds] = useState<{ email: string; password: string } | null>(null);

  const doLogin = useCallback(
    async (loginEmail: string, loginPassword: string) => {
      setError("");
      setLoading(true);
      try {
        const tokenData = await login(loginEmail, loginPassword);
        const [user, subscription] = await Promise.all([
          getMe(tokenData.access_token),
          getSubscription(tokenData.access_token)
        ]);
        onLogin({ token: tokenData.access_token, user, subscription });
      } catch (err) {
        if (err instanceof TypeError) {
          setServerOnline(false);
          setError("Servidor indisponível. Tente novamente.");
        } else {
          setError(err instanceof Error ? err.message : "Falha ao entrar.");
        }
      } finally {
        setLoading(false);
      }
    },
    [onLogin]
  );

  // Polling loop: every 6s during warmup, every 30s afterwards
  useEffect(() => {
    let destroyed = false;
    let pollHandle: ReturnType<typeof setTimeout>;
    const WARMUP_MS = 60_000;
    const POLL_WARMUP_MS = 6_000;
    const POLL_READY_MS = 30_000;

    // Hard 60-second warmup ceiling
    const warmupTimer = setTimeout(() => {
      if (!destroyed && phaseRef.current === "warming") {
        setPhase("ready");
      }
    }, WARMUP_MS);

    async function poll() {
      if (destroyed) return;
      const controller = new AbortController();
      const killSignal = setTimeout(() => controller.abort(), 5_000);
      try {
        await checkHealth(controller.signal);
        if (destroyed) return;
        setServerOnline(true);
        if (phaseRef.current === "warming") {
          setPhase("ready"); // early exit from warmup
        }
      } catch {
        if (destroyed) return;
        setServerOnline(false);
      } finally {
        clearTimeout(killSignal);
      }
      if (destroyed) return;
      pollHandle = setTimeout(poll, phaseRef.current === "warming" ? POLL_WARMUP_MS : POLL_READY_MS);
    }

    poll();

    return () => {
      destroyed = true;
      clearTimeout(warmupTimer);
      clearTimeout(pollHandle);
    };
  }, []);

  // Fire queued login once warmup ends
  useEffect(() => {
    if (phase === "ready" && pendingCreds) {
      const creds = pendingCreds;
      setPendingCreds(null);
      doLogin(creds.email, creds.password);
    }
  }, [phase, pendingCreds, doLogin]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    if (phase === "warming") {
      // Queue credentials; the effect above will fire them when warmup ends
      setLoading(true);
      setPendingCreds({ email, password });
      return;
    }
    await doLogin(email, password);
  }

  const statusClass =
    phase === "warming" ? "warming" : serverOnline === true ? "online" : serverOnline === false ? "offline" : "checking";
  const buttonLabel = loading && pendingCreds ? "Aguardando servidor..." : "Entrar no painel";

  return (
    <main className="login-screen">
      <section className="login-brand">
        <div className="login-product">
          <div className="login-logo-orb">
            <img src={stoneTagLogo} alt="" />
          </div>
          <strong>StoneTag</strong>
        </div>

        <div className="login-copy">
          <p className="eyebrow">Aplicativo desktop</p>
          <h1>
            Renomeie etiquetas com <span>IA.</span>
          </h1>
          <p>Selecione as fotos. O StoneTag identifica o código e salva tudo organizado.</p>
        </div>

        <div className="login-highlights">
          <div>
            <ImagePlus size={18} />
            <span>Leitura automática</span>
          </div>
          <div>
            <FolderOpen size={18} />
            <span>Pasta organizada</span>
          </div>
        </div>
      </section>

      <form className="login-card" onSubmit={submit}>
        <div className="login-card-brand">
          <div className="login-card-logo">
            <img src={stoneTagLogo} alt="" />
          </div>
          <strong>StoneTag</strong>
        </div>

        <div>
          <p className="eyebrow">Acesso</p>
          <h2>Bem-vindo de volta</h2>
          <span>Acesse sua conta para processar fotos.</span>
        </div>

        <label>
          <span>E-mail da conta</span>
          <input
            autoComplete="email"
            placeholder="email@empresa.com.br"
            required
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </label>

        <label>
          <span>Senha</span>
          <input
            autoComplete="current-password"
            required
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </label>

        {error ? (
          <div className="inline-error">
            <AlertCircle size={18} />
            {error}
          </div>
        ) : null}

        <UpdateBanner updateState={updateState} />

        <button className="primary-button" disabled={loading} type="submit">
          {loading ? <Loader2 className="spin" size={18} /> : <ShieldCheck size={18} />}
          {buttonLabel}
        </button>

        <div className={`backend-status ${statusClass}`}>
          {phase === "warming" ? (
            <>
              <Loader2 className="spin" size={14} />
              <span>Inicializando servidor...</span>
            </>
          ) : serverOnline === null ? (
            <>
              <span className="status-dot" />
              <span>Verificando servidor</span>
            </>
          ) : (
            <>
              <span className={`status-dot ${statusClass}`} />
              <span>{serverOnline ? "Servidor operacional" : "Servidor indisponível"}</span>
            </>
          )}
        </div>
      </form>
    </main>
  );
}

function Shell({
  session,
  updateState,
  activePage,
  onPageChange,
  onLogout,
  children
}: {
  session: Session;
  updateState?: UpdateState;
  activePage: PageKey;
  onPageChange: (page: PageKey) => void;
  onLogout: () => void;
  children: React.ReactNode;
}) {
  const percent = usagePercent(session.subscription);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-logo">
          <div className="sidebar-logo-mark">
            <img src={stoneTagLogo} alt="" />
          </div>
          <div>
            <strong>StoneTag</strong>
            <span>Desktop</span>
          </div>
        </div>

        <nav>
          <SidebarButton
            active={activePage === "process"}
            icon={<ImagePlus size={20} />}
            label="Processar"
            onClick={() => onPageChange("process")}
          />
          <SidebarButton
            active={activePage === "subscription"}
            icon={<CreditCard size={20} />}
            label="Assinatura"
            onClick={() => onPageChange("subscription")}
          />
          <SidebarButton
            active={activePage === "settings"}
            icon={<Settings size={20} />}
            label="Configuracoes"
            onClick={() => onPageChange("settings")}
          />
        </nav>

        <div className="sidebar-account">
          <div className="sidebar-account-user">
            <div className="avatar">{session.user.name.slice(0, 1).toUpperCase()}</div>
            <div className="sidebar-account-info">
              <strong>{session.user.name}</strong>
              <span>{session.user.email}</span>
            </div>
          </div>
          <div className="account-plan">
            {session.subscription.plan_name} · {session.subscription.used_images}/{session.subscription.monthly_image_limit}
          </div>
          <button className="ghost-button" type="button" onClick={onLogout}>
            <LogOut size={17} />
            Sair
          </button>
        </div>
      </aside>

      <main className="main-content">
        <header className="top-header">
          <div>
            <p className="eyebrow">{session.user.company_name}</p>
            <h1>{pageLabels[activePage]}</h1>
            <span>{session.user.email}</span>
          </div>

          <div className="header-right">
            <div className="usage-pill">
              <span>
                {session.subscription.used_images}/{session.subscription.monthly_image_limit} imagens usadas
              </span>
              <div className="usage-track">
                <div style={{ width: `${percent}%` }} />
              </div>
            </div>
            <Badge kind="plan">Plano {session.subscription.plan_name}</Badge>
            <Badge kind="success">Assinatura {translateSubscriptionStatus(session.subscription.status).toLowerCase()}</Badge>
            {updateState ? <Badge kind="neutral">v{updateState.installedVersion}</Badge> : null}
          </div>
        </header>

        <UpdateBanner updateState={updateState} />

        {children}
      </main>
    </div>
  );
}

function DropZone({
  selectedCount,
  onSelect
}: {
  selectedCount: number;
  onSelect: () => void;
}) {
  return (
    <button
      className="drop-zone"
      type="button"
      onClick={onSelect}
    >
      <div className="drop-icon">
        <UploadCloud size={38} />
      </div>
      <strong>{selectedCount > 0 ? `${selectedCount} foto(s) selecionada(s)` : "Clique para selecionar suas fotos"}</strong>
      <span>clique para selecionar imagens no computador</span>
    </button>
  );
}

function ProgressSection({ processed, total, processing }: { processed: number; total: number; processing: boolean }) {
  const percent = total > 0 ? Math.round((processed / total) * 100) : 0;
  return (
    <div className="progress-section">
      <div>
        <strong>
          {processed} de {total} fotos processadas
        </strong>
        <span>{processing ? "Processando" : total > 0 ? "Aguardando acao" : "Nenhuma foto selecionada"}</span>
      </div>
      <span>{percent}%</span>
      <div className="progress-track">
        <div style={{ width: `${percent}%` }} />
      </div>
    </div>
  );
}

function LogRow({ log }: { log: LogEntry }) {
  const outputFileName = log.outputFile ? fileNameFromPath(log.outputFile) : null;

  return (
    <div className={`log-row ${log.status}`}>
      {log.status === "success" ? (
        <CheckCircle2 size={18} />
      ) : log.status === "pending" ? (
        <Loader2 size={18} className="spin" />
      ) : (
        <AlertCircle size={18} />
      )}
      <div>
        <strong>{outputFileName ?? log.fileName}</strong>
        <span>{log.result}</span>
      </div>
      <div className="log-row-end">
        {log.outputFile ? (
          <button
            className="ghost-button small-button"
            type="button"
            onClick={() => openOutputDir(log.outputFile!)}
          >
            <FolderOpen size={13} />
            Abrir
          </button>
        ) : null}
        <time>{log.time}</time>
      </div>
    </div>
  );
}

function ProcessPage({
  token,
  onSubscriptionChange
}: {
  token: string;
  onSubscriptionChange: (updater: (current: Subscription) => Subscription) => void;
}) {
  const [images, setImages] = useState<string[]>([]);
  const [outputDir, setOutputDir] = useState("StoneTag - Renomeadas");
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [processing, setProcessing] = useState(false);
  const [processed, setProcessed] = useState(0);
  const [processError, setProcessError] = useState("");
  const canProcess = images.length > 0 && !processing;

  useEffect(() => {
    defaultOutputDir().then(setOutputDir).catch(() => undefined);
  }, []);

  async function addImages() {
    setProcessError("");
    try {
      const selected = await selectImages();
      const current = new Set(images);
      const unique = selected.filter((path) => !current.has(path));
      setImages((prev) => [...prev, ...unique]);
    } catch (err) {
      setProcessError(err instanceof Error ? err.message : "Nao foi possivel selecionar imagens.");
    }
  }

  async function chooseOutputDir() {
    setProcessError("");
    try {
      const selected = await selectOutputDir(outputDir);
      if (selected) {
        setOutputDir(selected);
      }
    } catch (err) {
      setProcessError(err instanceof Error ? err.message : "Nao foi possivel escolher a pasta.");
    }
  }

  async function openResult() {
    setProcessError("");
    try {
      await openOutputDir(outputDir);
    } catch (err) {
      setProcessError(err instanceof Error ? err.message : "Nao foi possivel abrir a pasta.");
    }
  }

  const applyWorkerEvent = useCallback(
    (event: WorkerEvent) => {
      if (event.type === "server_resolved") {
        onSubscriptionChange((current) => ({
          ...current,
          used_images: event.used_images ?? current.used_images,
          remaining_images: event.remaining_images ?? current.remaining_images,
          monthly_image_limit: event.monthly_image_limit ?? current.monthly_image_limit
        }));
      }

      if (event.type === "renamed" && event.file) {
        setProcessed((prev) => prev + 1);
        setLogs((prev) =>
          prev.map((log) =>
            log.id === event.file
              ? {
                  ...log,
                  outputFile: event.output_file,
                  result: event.code ? `${event.code} salvo` : "Arquivo salvo",
                  status: "success",
                  time: timeNow()
                }
              : log
          )
        );
      }

      if (event.type === "error") {
        if (event.file) {
          setProcessed((prev) => prev + 1);
          setLogs((prev) =>
            prev.map((log) =>
              log.id === event.file
                ? {
                    ...log,
                    result: event.message ?? "Erro ao processar",
                    status: "error",
                    time: timeNow()
                  }
                : log
            )
          );
        } else {
          setLogs((prev) => [
            {
              id: crypto.randomUUID(),
              fileName: "Worker",
              result: event.message ?? "Erro ao processar",
              status: "error",
              time: timeNow()
            },
            ...prev
          ]);
        }
      }
    },
    [onSubscriptionChange]
  );

  async function processSelected() {
    if (!canProcess) {
      return;
    }

    setProcessing(true);
    setProcessed(0);
    setProcessError("");
    setLogs(
      images.map((image) => ({
        id: image,
        fileName: fileNameFromPath(image),
        result: "Processando imagem...",
        status: "pending",
        time: timeNow()
      }))
    );

    try {
      await processImagesWithWorker({
        images,
        outputDir,
        accessToken: token,
        onEvent: applyWorkerEvent
      });
    } catch (err) {
      const message = err instanceof Error ? err.message : typeof err === "string" ? err : "Erro ao processar imagens.";
      setProcessError(message);
      setLogs((prev) =>
        prev.map((log) => ({
          ...log,
          result: message,
          status: "error",
          time: timeNow()
        }))
      );
      setProcessed(images.length);
    } finally {
      setProcessing(false);
    }
  }

  return (
    <div className="process-layout">
      <div className="process-main">
        <Card className="upload-card">
          <div className="section-heading">
            <div>
              <h2>Processar fotos</h2>
              <p>Selecione fotos de etiquetas para comecar.</p>
            </div>
            <Badge kind="neutral">{images.length} arquivo(s)</Badge>
          </div>

          <DropZone selectedCount={images.length} onSelect={addImages} />

          {processError ? (
            <div className="inline-error">
              <AlertCircle size={18} />
              {processError}
            </div>
          ) : null}

          <div className="action-row">
            <button className="primary-button" disabled={!canProcess} type="button" onClick={processSelected}>
              {processing ? <Loader2 className="spin" size={18} /> : <ImagePlus size={18} />}
              Processar fotos
            </button>
            <button className="secondary-button" disabled={images.length === 0 || processing} type="button" onClick={() => setImages([])}>
              Limpar selecao
            </button>
            <button className="secondary-button" disabled={processing} type="button" onClick={openResult}>
              <FolderOpen size={18} />
              Abrir resultado
            </button>
          </div>

          <ProgressSection processed={processed} processing={processing} total={images.length} />
        </Card>
      </div>

      <aside className="process-side">
        <Card>
          <div className="folder-card">
            <FolderOpen size={24} />
            <div>
              <h3>Pasta de saida</h3>
              <p>{outputDir}</p>
            </div>
          </div>
          <button className="secondary-button compact top-space" type="button" onClick={chooseOutputDir} disabled={processing}>
            Alterar pasta
          </button>
        </Card>

        <Card className="logs-card">
          <div className="logs-header">
            <h3>Logs recentes</h3>
            <button className="ghost-button small-button" type="button" onClick={() => setLogs([])}>
              Limpar
            </button>
          </div>
          <div className="logs-list">
            {logs.length === 0 ? <div className="empty-state">Nenhum processamento recente</div> : logs.map((log) => <LogRow key={log.id} log={log} />)}
          </div>
        </Card>
      </aside>
    </div>
  );
}

function SubscriptionPage({ subscription, onRefresh }: { subscription: Subscription; onRefresh: () => void }) {
  return (
    <div className="page-stack">
      <Card>
        <div className="section-heading">
          <div>
            <h2>{subscription.company_name}</h2>
            <p>
              {subscription.plan_name} | {subscription.period}
            </p>
          </div>
          <Badge kind="success">{translateSubscriptionStatus(subscription.status)}</Badge>
        </div>

        <div className="details-grid">
          <div>
            <span>Limite mensal</span>
            <strong>{subscription.monthly_image_limit}</strong>
          </div>
          <div>
            <span>Usadas</span>
            <strong>{subscription.used_images}</strong>
          </div>
          <div>
            <span>Restantes</span>
            <strong>{subscription.remaining_images}</strong>
          </div>
          <div>
            <span>Plano</span>
            <strong>{subscription.plan_code}</strong>
          </div>
        </div>

        <button className="secondary-button compact" type="button" onClick={onRefresh}>
          <RefreshCw size={18} />
          Atualizar plano
        </button>
      </Card>
    </div>
  );
}

function SettingsPage({
  session,
  updateState,
  onCheckUpdate
}: {
  session: Session;
  updateState?: UpdateState;
  onCheckUpdate: () => Promise<unknown>;
}) {
  const [checking, setChecking] = useState(false);
  const [checkedAt, setCheckedAt] = useState<string | null>(null);

  const installedVersion = updateState?.installedVersion ?? "dev";
  const latestVersion = updateState?.latestVersion;
  const updateAvailable = updateState?.updateAvailable ?? false;

  async function handleCheckUpdate() {
    setChecking(true);
    try {
      await onCheckUpdate();
      setCheckedAt(timeNow());
    } finally {
      setChecking(false);
    }
  }

  return (
    <div className="page-stack">
      <Card>
        <h2>Conta</h2>
        <div className="settings-list">
          <div>
            <span>Nome</span>
            <strong>{session.user.name}</strong>
          </div>
          <div>
            <span>E-mail</span>
            <strong>{session.user.email}</strong>
          </div>
          <div>
            <span>Empresa</span>
            <strong>{session.user.company_name}</strong>
          </div>
          <div>
            <span>Plano</span>
            <strong>{session.subscription.plan_name}</strong>
          </div>
          <div>
            <span>Status do plano</span>
            <strong>{translateSubscriptionStatus(session.subscription.status)}</strong>
          </div>
        </div>
      </Card>

      <Card>
        <h2>Versao</h2>
        <div className="settings-list">
          <div>
            <span>Versao instalada</span>
            <strong>{installedVersion}</strong>
          </div>
          <div>
            <span>Atualizacoes</span>
            <strong>
              {updateAvailable && latestVersion ? `Nova versao ${latestVersion} disponivel` : "App atualizado"}
            </strong>
          </div>
          {checkedAt ? (
            <div>
              <span>Ultima verificacao</span>
              <strong>{checkedAt}</strong>
            </div>
          ) : null}
        </div>

        <div className="action-row top-space">
          <button className="secondary-button compact" type="button" onClick={handleCheckUpdate} disabled={checking}>
            {checking ? <Loader2 className="spin" size={18} /> : <RefreshCw size={18} />}
            Buscar atualizacao
          </button>
          {updateAvailable && updateState ? (
            <button
              className="primary-button compact"
              type="button"
              onClick={() => openUpdateDownload(updateState.downloadUrl)}
            >
              <Download size={18} />
              Baixar atualizacao
            </button>
          ) : null}
        </div>
      </Card>
    </div>
  );
}

const SESSION_KEY = "stonetag.session";

export default function App() {
  const [session, setSession] = useState<Session | null>(() => {
    // Restaura a sessao salva no PC ao abrir o app (mantem logada).
    try {
      const saved = localStorage.getItem(SESSION_KEY);
      return saved ? (JSON.parse(saved) as Session) : null;
    } catch {
      return null;
    }
  });
  const [version, setVersion] = useState<VersionInfo | undefined>();
  const [installedVersion, setInstalledVersion] = useState("dev");
  const [activePage, setActivePage] = useState<PageKey>("process");

  useEffect(() => {
    getVersion().then(setVersion).catch(() => setVersion(undefined));
    getInstalledAppVersion().then(setInstalledVersion).catch(() => setInstalledVersion("dev"));
  }, []);

  // Salva a sessao no PC sempre que ela muda, pra nao pedir login toda vez.
  useEffect(() => {
    if (session) {
      localStorage.setItem(SESSION_KEY, JSON.stringify(session));
    }
  }, [session]);

  const updateState = useMemo(() => buildUpdateState(version, installedVersion), [installedVersion, version]);

  const content = useMemo(() => {
    if (!session) {
      return null;
    }

    if (activePage === "process") {
      return (
        <ProcessPage
          token={session.token}
          onSubscriptionChange={(updater) =>
            setSession((current) => (current ? { ...current, subscription: updater(current.subscription) } : current))
          }
        />
      );
    }

    if (activePage === "subscription") {
      return (
        <SubscriptionPage
          subscription={session.subscription}
          onRefresh={async () => {
            const subscription = await getSubscription(session.token);
            setSession({ ...session, subscription });
          }}
        />
      );
    }

    return (
      <SettingsPage
        session={session}
        updateState={updateState}
        onCheckUpdate={() => getVersion().then(setVersion).catch(() => undefined)}
      />
    );
  }, [activePage, session, updateState]);

  if (updateState?.updateRequired) {
    return <RequiredUpdateScreen updateState={updateState} />;
  }

  if (!session) {
    return <LoginPage onLogin={setSession} updateState={updateState} />;
  }

  return (
    <Shell
      activePage={activePage}
      session={session}
      updateState={updateState}
      onLogout={() => {
        localStorage.removeItem(SESSION_KEY);
        setSession(null);
        setActivePage("process");
      }}
      onPageChange={setActivePage}
    >
      {content}
    </Shell>
  );
}
