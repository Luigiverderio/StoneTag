export type User = {
  id: number;
  email: string;
  name: string;
  role: string;
  company_id: number;
  company_name: string;
};

export type Subscription = {
  company_name: string;
  plan_code: string;
  plan_name: string;
  status: string;
  period: string;
  monthly_image_limit: number;
  used_images: number;
  remaining_images: number;
};

export type VersionInfo = {
  latest_version: string;
  minimum_version: string;
  download_url: string;
};

export type ExtractResult = {
  codigo: string;
  used_images: number;
  remaining_images: number;
  monthly_image_limit: number;
};

export type AdminPlan = {
  id: number;
  code: string;
  name: string;
  monthly_image_limit: number;
  is_active: boolean;
};

export type AdminSubscriptionInfo = {
  id: number;
  plan_id: number;
  plan_code: string;
  plan_name: string;
  monthly_image_limit: number;
  status: string;
  current_period: string;
} | null;

export type AdminCompany = {
  id: number;
  name: string;
  created_at: string;
  user_count: number;
  subscription: AdminSubscriptionInfo;
};

export type AdminUser = {
  id: number;
  company_id: number;
  company_name: string;
  email: string;
  name: string;
  role: string;
  is_active: boolean;
  created_at: string;
};

export type LogEntry = {
  id: string;
  fileName: string;
  result: string;
  outputFile?: string;
  time: string;
  status: "success" | "error" | "pending";
};
