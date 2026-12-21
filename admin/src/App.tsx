import { FormEvent, useEffect, useMemo, useState } from "react";

import {
  API_BASE_URL,
  createCompany,
  createPlan,
  createUser,
  deleteCompany,
  deletePlan,
  deleteUser,
  getMe,
  listCompanies,
  listPlans,
  listUsage,
  listUsers,
  login,
  resetUserPassword,
  updateCompanySubscription,
  updatePlan,
  updateUser
} from "./api";
import type { AdminCompany, AdminPlan, AdminUsage, AdminUser, CurrentUser } from "./types";

type Page = "companies" | "users" | "plans" | "usage";

type Session = {
  token: string;
  user: CurrentUser;
};

type AdminData = {
  companies: AdminCompany[];
  users: AdminUser[];
  plans: AdminPlan[];
  usage: AdminUsage[];
};

const emptyData: AdminData = {
  companies: [],
  users: [],
  plans: [],
  usage: []
};

const pageLabels: Record<Page, string> = {
  companies: "Empresas",
  users: "Usuarios",
  plans: "Planos",
  usage: "Uso mensal"
};

function currentPeriod() {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "short",
    timeStyle: "short"
  }).format(new Date(value));
}

function Badge({ children, tone = "neutral" }: { children: React.ReactNode; tone?: "neutral" | "success" | "danger" }) {
  return <span className={`badge ${tone}`}>{children}</span>;
}

function EmptyState({ children }: { children: React.ReactNode }) {
  return <div className="empty-state">{children}</div>;
}

function LoginPage({ onLogin }: { onLogin: (session: Session) => void }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const tokenData = await login(email, password);
      const user = await getMe(tokenData.access_token);
      if (user.role !== "admin") {
        setError("Este usuario nao tem permissao de administrador.");
        return;
      }
      localStorage.setItem("stonetag_admin_token", tokenData.access_token);
      onLogin({ token: tokenData.access_token, user });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao entrar.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-screen">
      <form className="login-panel" onSubmit={submit}>
        <div>
          <p className="eyebrow">StoneTag Admin</p>
          <h1>Acesso administrativo</h1>
          <span className="muted">{API_BASE_URL}</span>
        </div>

        <label>
          <span>Email</span>
          <input
            autoComplete="email"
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

        {error ? <div className="error-box">{error}</div> : null}

        <button className="primary-button" disabled={loading} type="submit">
          {loading ? "Entrando..." : "Entrar"}
        </button>
      </form>
    </main>
  );
}

function CompanyPlanEditor({
  company,
  plans,
  onSave
}: {
  company: AdminCompany;
  plans: AdminPlan[];
  onSave: (companyId: number, planId: number, status: "active" | "blocked" | "expired") => Promise<void>;
}) {
  const activePlans = plans.filter((plan) => plan.is_active);
  const initialPlanId = company.subscription?.plan_id ?? activePlans[0]?.id ?? "";
  const [planId, setPlanId] = useState<string>(String(initialPlanId));
  const [status, setStatus] = useState<"active" | "blocked" | "expired">(
    (company.subscription?.status as "active" | "blocked" | "expired" | undefined) ?? "active"
  );
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setPlanId(String(company.subscription?.plan_id ?? activePlans[0]?.id ?? ""));
    setStatus((company.subscription?.status as "active" | "blocked" | "expired" | undefined) ?? "active");
  }, [company.id, company.subscription?.plan_id, company.subscription?.status, activePlans[0]?.id]);

  async function save() {
    if (!planId) {
      return;
    }
    setSaving(true);
    try {
      await onSave(company.id, Number(planId), status);
    } finally {
      setSaving(false);
    }
  }

  if (activePlans.length === 0) {
    return <span className="muted">Nenhum plano ativo</span>;
  }

  return (
    <div className="inline-form">
      <select value={planId} onChange={(event) => setPlanId(event.target.value)}>
        {activePlans.map((plan) => (
          <option key={plan.id} value={plan.id}>
            {plan.name}
          </option>
        ))}
      </select>
      <select value={status} onChange={(event) => setStatus(event.target.value as "active" | "blocked" | "expired")}>
        <option value="active">active</option>
        <option value="blocked">blocked</option>
        <option value="expired">expired</option>
      </select>
      <button className="small-button" disabled={saving} type="button" onClick={save}>
        {saving ? "Salvando" : "Salvar"}
      </button>
    </div>
  );
}

function CompaniesPage({
  companies,
  plans,
  onCreate,
  onSubscriptionChange,
  onDelete
}: {
  companies: AdminCompany[];
  plans: AdminPlan[];
  onCreate: (name: string) => Promise<void>;
  onSubscriptionChange: (companyId: number, planId: number, status: "active" | "blocked" | "expired") => Promise<void>;
  onDelete: (company: AdminCompany) => Promise<void>;
}) {
  const [name, setName] = useState("");
  const [saving, setSaving] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    try {
      await onCreate(name);
      setName("");
    } finally {
      setSaving(false);
    }
  }

  async function deleteSelectedCompany(company: AdminCompany) {
    const confirmed = window.confirm(`Excluir a empresa ${company.name}? Essa acao nao pode ser desfeita.`);
    if (!confirmed) {
      return;
    }
    await onDelete(company);
  }

  return (
    <div className="page-grid">
      <section className="panel">
        <h2>Criar empresa</h2>
        <form className="stack-form" onSubmit={submit}>
          <label>
            <span>Nome</span>
            <input required value={name} onChange={(event) => setName(event.target.value)} />
          </label>
          <button className="primary-button" disabled={saving} type="submit">
            {saving ? "Criando..." : "Criar empresa"}
          </button>
        </form>
      </section>

      <section className="panel wide-panel">
        <div className="section-header">
          <h2>Empresas</h2>
          <span>{companies.length} registro(s)</span>
        </div>
        {companies.length === 0 ? (
          <EmptyState>Nenhuma empresa cadastrada.</EmptyState>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Empresa</th>
                  <th>Usuarios</th>
                  <th>Plano atual</th>
                  <th>Status</th>
                  <th>Alterar plano</th>
                  <th>Acoes</th>
                </tr>
              </thead>
              <tbody>
                {companies.map((company) => (
                  <tr key={company.id}>
                    <td>
                      <strong>{company.name}</strong>
                      <span className="muted">Criada em {formatDate(company.created_at)}</span>
                    </td>
                    <td>{company.user_count}</td>
                    <td>{company.subscription?.plan_name ?? "Sem plano"}</td>
                    <td>
                      <Badge tone={company.subscription?.status === "active" ? "success" : "neutral"}>
                        {company.subscription?.status ?? "sem assinatura"}
                      </Badge>
                    </td>
                    <td>
                      <CompanyPlanEditor company={company} plans={plans} onSave={onSubscriptionChange} />
                    </td>
                    <td className="action-cell">
                      <div className="row-actions">
                        <button className="small-button danger-button" type="button" onClick={() => deleteSelectedCompany(company)}>
                          Excluir
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

function UsersPage({
  companies,
  users,
  onCreate,
  onToggleActive,
  onResetPassword,
  onDelete
}: {
  companies: AdminCompany[];
  users: AdminUser[];
  onCreate: (payload: {
    company_id: number;
    email: string;
    password: string;
    name: string;
    role: "admin" | "user";
    is_active: boolean;
  }) => Promise<void>;
  onToggleActive: (user: AdminUser) => Promise<void>;
  onResetPassword: (user: AdminUser, password: string) => Promise<void>;
  onDelete: (user: AdminUser) => Promise<void>;
}) {
  const [companyId, setCompanyId] = useState<string>(String(companies[0]?.id ?? ""));
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<"admin" | "user">("user");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!companyId && companies[0]?.id) {
      setCompanyId(String(companies[0].id));
    }
  }, [companies, companyId]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!companyId) {
      return;
    }
    setSaving(true);
    try {
      await onCreate({
        company_id: Number(companyId),
        email,
        password,
        name,
        role,
        is_active: true
      });
      setEmail("");
      setName("");
      setPassword("");
      setRole("user");
    } finally {
      setSaving(false);
    }
  }

  async function resetPassword(user: AdminUser) {
    const nextPassword = window.prompt(`Nova senha para ${user.email}`);
    if (!nextPassword) {
      return;
    }
    await onResetPassword(user, nextPassword);
  }

  async function deleteSelectedUser(user: AdminUser) {
    const confirmed = window.confirm(`Excluir o usuario ${user.email}? Essa acao nao pode ser desfeita.`);
    if (!confirmed) {
      return;
    }
    await onDelete(user);
  }

  return (
    <div className="page-grid">
      <section className="panel">
        <h2>Criar usuario</h2>
        <form className="stack-form" onSubmit={submit}>
          <label>
            <span>Empresa</span>
            <select required value={companyId} onChange={(event) => setCompanyId(event.target.value)}>
              {companies.map((company) => (
                <option key={company.id} value={company.id}>
                  {company.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span>Nome</span>
            <input required value={name} onChange={(event) => setName(event.target.value)} />
          </label>
          <label>
            <span>Email</span>
            <input required type="email" value={email} onChange={(event) => setEmail(event.target.value)} />
          </label>
          <label>
            <span>Senha inicial</span>
            <input required minLength={8} type="password" value={password} onChange={(event) => setPassword(event.target.value)} />
          </label>
          <label>
            <span>Papel</span>
            <select value={role} onChange={(event) => setRole(event.target.value as "admin" | "user")}>
              <option value="user">user</option>
              <option value="admin">admin</option>
            </select>
          </label>
          <button className="primary-button" disabled={saving || companies.length === 0} type="submit">
            {saving ? "Criando..." : "Criar usuario"}
          </button>
        </form>
      </section>

      <section className="panel wide-panel">
        <div className="section-header">
          <h2>Usuarios</h2>
          <span>{users.length} registro(s)</span>
        </div>
        {users.length === 0 ? (
          <EmptyState>Nenhum usuario cadastrado.</EmptyState>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Usuario</th>
                  <th>Empresa</th>
                  <th>Papel</th>
                  <th>Status</th>
                  <th>Acoes</th>
                </tr>
              </thead>
              <tbody>
                {users.map((user) => (
                  <tr key={user.id}>
                    <td>
                      <strong>{user.name}</strong>
                      <span className="muted">{user.email}</span>
                    </td>
                    <td>{user.company_name}</td>
                    <td>{user.role}</td>
                    <td>
                      <Badge tone={user.is_active ? "success" : "danger"}>{user.is_active ? "ativo" : "inativo"}</Badge>
                    </td>
                    <td>
                      <div className="button-row">
                        <button className="small-button" type="button" onClick={() => onToggleActive(user)}>
                          {user.is_active ? "Desativar" : "Ativar"}
                        </button>
                        <button className="small-button" type="button" onClick={() => resetPassword(user)}>
                          Resetar senha
                        </button>
                        <button className="small-button danger-button" type="button" onClick={() => deleteSelectedUser(user)}>
                          Excluir
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

function PlanRow({
  plan,
  onSave,
  onDelete
}: {
  plan: AdminPlan;
  onSave: (planId: number, payload: { code: string; name: string; monthly_image_limit: number; is_active: boolean }) => Promise<void>;
  onDelete: (plan: AdminPlan) => Promise<void>;
}) {
  const [code, setCode] = useState(plan.code);
  const [name, setName] = useState(plan.name);
  const [limit, setLimit] = useState(String(plan.monthly_image_limit));
  const [isActive, setIsActive] = useState(plan.is_active);
  const [saving, setSaving] = useState(false);

  async function save() {
    setSaving(true);
    try {
      await onSave(plan.id, {
        code,
        name,
        monthly_image_limit: Number(limit),
        is_active: isActive
      });
    } finally {
      setSaving(false);
    }
  }

  async function deleteSelectedPlan() {
    const confirmed = window.confirm(`Excluir o plano ${plan.name}? Essa acao nao pode ser desfeita.`);
    if (!confirmed) {
      return;
    }
    await onDelete(plan);
  }

  return (
    <tr>
      <td>
        <input value={code} onChange={(event) => setCode(event.target.value)} />
      </td>
      <td>
        <input value={name} onChange={(event) => setName(event.target.value)} />
      </td>
      <td>
        <input min={1} type="number" value={limit} onChange={(event) => setLimit(event.target.value)} />
      </td>
      <td>
        <label className="checkbox-label">
          <input checked={isActive} type="checkbox" onChange={(event) => setIsActive(event.target.checked)} />
          Ativo
        </label>
      </td>
      <td className="action-cell">
        <div className="row-actions">
          <button className="small-button" disabled={saving} type="button" onClick={save}>
            {saving ? "Salvando" : "Salvar"}
          </button>
          <button className="small-button danger-button" type="button" onClick={deleteSelectedPlan}>
            Excluir
          </button>
        </div>
      </td>
    </tr>
  );
}

function PlansPage({
  plans,
  onCreate,
  onSave,
  onDelete
}: {
  plans: AdminPlan[];
  onCreate: (payload: { code: string; name: string; monthly_image_limit: number; is_active: boolean }) => Promise<void>;
  onSave: (planId: number, payload: { code: string; name: string; monthly_image_limit: number; is_active: boolean }) => Promise<void>;
  onDelete: (plan: AdminPlan) => Promise<void>;
}) {
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [limit, setLimit] = useState("350");
  const [saving, setSaving] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    try {
      await onCreate({
        code,
        name,
        monthly_image_limit: Number(limit),
        is_active: true
      });
      setCode("");
      setName("");
      setLimit("350");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="page-grid">
      <section className="panel">
        <h2>Criar plano</h2>
        <form className="stack-form" onSubmit={submit}>
          <label>
            <span>Codigo</span>
            <input required value={code} onChange={(event) => setCode(event.target.value)} />
          </label>
          <label>
            <span>Nome</span>
            <input required value={name} onChange={(event) => setName(event.target.value)} />
          </label>
          <label>
            <span>Limite mensal</span>
            <input min={1} required type="number" value={limit} onChange={(event) => setLimit(event.target.value)} />
          </label>
          <button className="primary-button" disabled={saving} type="submit">
            {saving ? "Criando..." : "Criar plano"}
          </button>
        </form>
      </section>

      <section className="panel wide-panel">
        <div className="section-header">
          <h2>Planos</h2>
          <span>{plans.length} registro(s)</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Codigo</th>
                <th>Nome</th>
                <th>Limite mensal</th>
                <th>Status</th>
                <th>Acoes</th>
              </tr>
            </thead>
            <tbody>{plans.map((plan) => <PlanRow key={plan.id} plan={plan} onSave={onSave} onDelete={onDelete} />)}</tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

function UsagePage({
  companies,
  usage,
  onFilter
}: {
  companies: AdminCompany[];
  usage: AdminUsage[];
  onFilter: (period: string, companyId?: number) => Promise<void>;
}) {
  const [period, setPeriod] = useState(currentPeriod());
  const [companyId, setCompanyId] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    try {
      await onFilter(period, companyId ? Number(companyId) : undefined);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <form className="filter-row" onSubmit={submit}>
          <label>
            <span>Periodo</span>
            <input required pattern="\d{4}-\d{2}" value={period} onChange={(event) => setPeriod(event.target.value)} />
          </label>
          <label>
            <span>Empresa</span>
            <select value={companyId} onChange={(event) => setCompanyId(event.target.value)}>
              <option value="">Todas</option>
              {companies.map((company) => (
                <option key={company.id} value={company.id}>
                  {company.name}
                </option>
              ))}
            </select>
          </label>
          <button className="primary-button compact" disabled={loading} type="submit">
            {loading ? "Carregando..." : "Filtrar"}
          </button>
        </form>
      </section>

      <section className="panel">
        <div className="section-header">
          <h2>Uso mensal</h2>
          <span>{usage.length} registro(s)</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Empresa</th>
                <th>Periodo</th>
                <th>Plano</th>
                <th>Uso</th>
                <th>Restante</th>
              </tr>
            </thead>
            <tbody>
              {usage.map((row) => (
                <tr key={`${row.company_id}-${row.period}`}>
                  <td>{row.company_name}</td>
                  <td>{row.period}</td>
                  <td>{row.plan_name ?? "Sem plano"}</td>
                  <td>
                    <strong>
                      {row.used_images} / {row.monthly_image_limit}
                    </strong>
                  </td>
                  <td>{row.remaining_images}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

export default function App() {
  const [session, setSession] = useState<Session | null>(null);
  const [page, setPage] = useState<Page>("companies");
  const [data, setData] = useState<AdminData>(emptyData);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const activePageTitle = pageLabels[page];

  const activeCompanies = useMemo(() => data.companies.slice().sort((a, b) => a.name.localeCompare(b.name)), [data.companies]);

  async function loadAdminData(token: string, period = currentPeriod()) {
    const [companies, users, plans, usage] = await Promise.all([
      listCompanies(token),
      listUsers(token),
      listPlans(token),
      listUsage(token, { period })
    ]);
    setData({ companies, users, plans, usage });
  }

  async function runAction(action: () => Promise<void>, successMessage: string) {
    if (!session) {
      return;
    }
    setError("");
    setMessage("");
    try {
      await action();
      await loadAdminData(session.token);
      setMessage(successMessage);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Operacao falhou.");
    }
  }

  useEffect(() => {
    const token = localStorage.getItem("stonetag_admin_token");
    if (!token) {
      setLoading(false);
      return;
    }

    getMe(token)
      .then(async (user) => {
        if (user.role !== "admin") {
          localStorage.removeItem("stonetag_admin_token");
          setError("Sessao salva nao pertence a um administrador.");
          return;
        }
        setSession({ token, user });
        await loadAdminData(token);
      })
      .catch(() => {
        localStorage.removeItem("stonetag_admin_token");
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!session) {
      return;
    }
    setLoading(true);
    loadAdminData(session.token)
      .catch((err) => setError(err instanceof Error ? err.message : "Falha ao carregar admin."))
      .finally(() => setLoading(false));
  }, [session]);

  if (loading) {
    return <main className="loading-screen">Carregando StoneTag Admin...</main>;
  }

  if (!session) {
    return <LoginPage onLogin={setSession} />;
  }

  return (
    <div className="admin-shell">
      <aside className="sidebar">
        <div className="brand-block">
          <strong>StoneTag</strong>
          <span>Admin</span>
        </div>
        <nav>
          {(Object.keys(pageLabels) as Page[]).map((key) => (
            <button key={key} className={page === key ? "active" : ""} type="button" onClick={() => setPage(key)}>
              {pageLabels[key]}
            </button>
          ))}
        </nav>
        <div className="account-block">
          <strong>{session.user.name}</strong>
          <span>{session.user.email}</span>
          <button
            className="secondary-button"
            type="button"
            onClick={() => {
              localStorage.removeItem("stonetag_admin_token");
              setSession(null);
              setData(emptyData);
            }}
          >
            Sair
          </button>
        </div>
      </aside>

      <main className="content">
        <header className="topbar">
          <div>
            <p className="eyebrow">Painel administrativo</p>
            <h1>{activePageTitle}</h1>
          </div>
          <button
            className="secondary-button compact"
            type="button"
            onClick={() => runAction(async () => loadAdminData(session.token), "Dados atualizados.")}
          >
            Atualizar
          </button>
        </header>

        {message ? <div className="success-box">{message}</div> : null}
        {error ? <div className="error-box">{error}</div> : null}

        {page === "companies" ? (
          <CompaniesPage
            companies={activeCompanies}
            plans={data.plans}
            onCreate={(name) => runAction(() => createCompany(session.token, { name }).then(() => undefined), "Empresa criada.")}
            onSubscriptionChange={(companyId, planId, status) =>
              runAction(
                () => updateCompanySubscription(session.token, companyId, { plan_id: planId, status }).then(() => undefined),
                "Assinatura atualizada."
              )
            }
            onDelete={(company) =>
              runAction(() => deleteCompany(session.token, company.id), "Empresa excluida.")
            }
          />
        ) : null}

        {page === "users" ? (
          <UsersPage
            companies={activeCompanies}
            users={data.users}
            onCreate={(payload) => runAction(() => createUser(session.token, payload).then(() => undefined), "Usuario criado.")}
            onToggleActive={(user) =>
              runAction(() => updateUser(session.token, user.id, { is_active: !user.is_active }).then(() => undefined), "Usuario atualizado.")
            }
            onResetPassword={(user, password) =>
              runAction(() => resetUserPassword(session.token, user.id, password).then(() => undefined), "Senha atualizada.")
            }
            onDelete={(user) =>
              runAction(() => deleteUser(session.token, user.id), "Usuario excluido.")
            }
          />
        ) : null}

        {page === "plans" ? (
          <PlansPage
            plans={data.plans}
            onCreate={(payload) => runAction(() => createPlan(session.token, payload).then(() => undefined), "Plano criado.")}
            onSave={(planId, payload) => runAction(() => updatePlan(session.token, planId, payload).then(() => undefined), "Plano atualizado.")}
            onDelete={(plan) =>
              runAction(() => deletePlan(session.token, plan.id), "Plano excluido.")
            }
          />
        ) : null}

        {page === "usage" ? (
          <UsagePage
            companies={activeCompanies}
            usage={data.usage}
            onFilter={async (period, companyId) => {
              setError("");
              setMessage("");
              try {
                const usage = await listUsage(session.token, { period, companyId });
                setData((current) => ({ ...current, usage }));
                setMessage("Uso carregado.");
              } catch (err) {
                setError(err instanceof Error ? err.message : "Falha ao carregar uso.");
              }
            }}
          />
        ) : null}
      </main>
    </div>
  );
}
