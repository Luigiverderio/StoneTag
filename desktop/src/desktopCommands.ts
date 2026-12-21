import { Channel, invoke } from "@tauri-apps/api/core";

import { API_BASE_URL } from "./api";

declare global {
  interface Window {
    __TAURI_INTERNALS__?: unknown;
  }
}

export type WorkerEvent = {
  type?: string;
  file?: string;
  corrected_file?: string;
  output_file?: string;
  code?: string;
  message?: string;
  used_images?: number;
  remaining_images?: number;
  monthly_image_limit?: number;
  total?: number;
  index?: number;
};

function ensureTauri() {
  if (!window.__TAURI_INTERNALS__) {
    throw new Error("Este recurso so funciona no executavel Tauri.");
  }
}

export async function defaultOutputDir() {
  ensureTauri();
  return invoke<string>("default_output_dir");
}

export async function getInstalledAppVersion() {
  if (!window.__TAURI_INTERNALS__) {
    return "dev";
  }
  return invoke<string>("app_version");
}

export async function selectImages() {
  ensureTauri();
  return invoke<string[]>("select_images");
}

export async function selectOutputDir(currentDir?: string) {
  ensureTauri();
  return invoke<string | null>("select_output_dir", { currentDir });
}

export async function openOutputDir(path: string) {
  ensureTauri();
  return invoke<void>("open_path", { path });
}

export async function openExternalUrl(url: string) {
  if (!window.__TAURI_INTERNALS__) {
    window.open(url, "_blank", "noopener,noreferrer");
    return;
  }
  return invoke<void>("open_url", { url });
}

export async function processImagesWithWorker(params: {
  images: string[];
  outputDir: string;
  accessToken: string;
  onEvent: (event: WorkerEvent) => void;
}) {
  ensureTauri();
  const channel = new Channel<WorkerEvent>();
  channel.onmessage = params.onEvent;
  return invoke<void>("process_images", {
    payload: {
      type: "process_images",
      images: params.images,
      output_dir: params.outputDir,
      server_url: API_BASE_URL,
      access_token: params.accessToken
    },
    onEvent: channel
  });
}
