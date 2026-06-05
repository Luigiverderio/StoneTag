export type TokenResponse = {
  access_token: string;
  token_type: string;
};

export type CurrentUser = {
  id: number;
  email: string;
  name: string;
  role: string;
  company_id: number;
  company_name: string;
};

export type AdminPlan = {
  id: number;
  code: string;
  name: string;
  monthly_image_limit: number;
  is_active: boolean;
};

export type AdminSubscription = {
  id: number;
  plan_id: number;
  plan_code: string;
  plan_name: string;
  monthly_image_limit: number;
  status: string;
  current_period: string;
};

export type AdminCompany = {
  id: number;
  name: string;
  created_at: string;
  user_count: number;
  subscription: AdminSubscription | null;
};

export type AdminUser = {
  id: number;
  company_id: number;
  company_name: string;
  email: string;
  name: string;
  role: "admin" | "user";
  is_active: boolean;
  created_at: string;
};

export type AdminUsage = {
  company_id: number;
  company_name: string;
  period: string;
  plan_name: string | null;
  monthly_image_limit: number;
  used_images: number;
  remaining_images: number;
};

export type CompanyCreate = {
  name: string;
};

export type UserCreate = {
  company_id: number;
  email: string;
  password: string;
  name: string;
  role: "admin" | "user";
  is_active: boolean;
};

export type UserUpdate = Partial<Pick<AdminUser, "company_id" | "email" | "name" | "role" | "is_active">>;

export type PlanCreate = {
  code: string;
  name: string;
  monthly_image_limit: number;
  is_active: boolean;
};

export type PlanUpdate = Partial<PlanCreate>;

export type SubscriptionUpdate = {
  plan_id: number;
  status: "active" | "blocked" | "expired";
};
