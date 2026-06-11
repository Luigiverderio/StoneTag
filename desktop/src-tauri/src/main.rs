#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::{
    env,
    io::Write,
    path::{Path, PathBuf},
    process::{Command, Stdio},
};

use serde::{Deserialize, Serialize};
use serde_json::Value;

#[derive(Debug, Deserialize)]
struct ProcessImagesPayload {
    images: Vec<String>,
    output_dir: String,
    server_url: String,
    access_token: String,
}

#[derive(Debug, Serialize)]
struct WorkerEvent {
    #[serde(flatten)]
    data: Value,
}

fn find_project_root() -> Result<PathBuf, String> {
    if let Ok(root) = env::var("STONETAG_PROJECT_ROOT") {
        let path = PathBuf::from(root);
        if path.join("worker").join("stonetag_worker").join("main.py").exists() {
            return Ok(path);
        }
    }

    let mut candidates = Vec::new();
    if let Ok(exe) = env::current_exe() {
        candidates.extend(exe.ancestors().map(Path::to_path_buf));
    }
    if let Ok(cwd) = env::current_dir() {
        candidates.extend(cwd.ancestors().map(Path::to_path_buf));
    }

    candidates
        .into_iter()
        .find(|candidate| {
            candidate
                .join("worker")
                .join("stonetag_worker")
                .join("main.py")
                .exists()
        })
        .ok_or_else(|| "Nao encontrei a raiz do projeto StoneTag para executar o worker.".to_string())
}

fn python_executable(project_root: &Path) -> String {
    if let Ok(python) = env::var("STONETAG_WORKER_PYTHON") {
        return python;
    }

    let venv_python = project_root.join(".venv").join("Scripts").join("python.exe");
    if venv_python.exists() {
        return venv_python.to_string_lossy().to_string();
    }

    "python".to_string()
}

fn default_output_path() -> PathBuf {
    dirs::desktop_dir()
        .unwrap_or_else(|| env::current_dir().unwrap_or_else(|_| PathBuf::from(".")))
        .join("StoneTag - Renomeadas")
}

#[tauri::command]
fn default_output_dir() -> String {
    default_output_path().to_string_lossy().to_string()
}

#[tauri::command]
fn app_version() -> String {
    env!("CARGO_PKG_VERSION").to_string()
}

#[tauri::command]
fn select_images() -> Vec<String> {
    rfd::FileDialog::new()
        .add_filter("Imagens", &["jpg", "jpeg", "png"])
        .pick_files()
        .unwrap_or_default()
        .into_iter()
        .map(|path| path.to_string_lossy().to_string())
        .collect()
}

#[tauri::command]
fn select_output_dir(current_dir: Option<String>) -> Option<String> {
    let dialog = if let Some(path) = current_dir {
        rfd::FileDialog::new().set_directory(path)
    } else {
        rfd::FileDialog::new().set_directory(default_output_path())
    };

    dialog
        .pick_folder()
        .map(|path| path.to_string_lossy().to_string())
}

#[tauri::command]
fn open_url(url: String) -> Result<(), String> {
    if !(url.starts_with("https://") || url.starts_with("http://")) {
        return Err("URL de atualizacao invalida.".to_string());
    }

    #[cfg(target_os = "windows")]
    let mut command = {
        let mut command = Command::new("rundll32");
        command.arg("url.dll,FileProtocolHandler").arg(&url);
        command
    };

    #[cfg(target_os = "macos")]
    let mut command = {
        let mut command = Command::new("open");
        command.arg(&url);
        command
    };

    #[cfg(all(unix, not(target_os = "macos")))]
    let mut command = {
        let mut command = Command::new("xdg-open");
        command.arg(&url);
        command
    };

    command
        .spawn()
        .map(|_| ())
        .map_err(|error| format!("Nao foi possivel abrir a atualizacao: {error}"))
}

#[tauri::command]
fn open_path(path: String) -> Result<(), String> {
    let path = PathBuf::from(path);
    if !path.exists() {
        return Err(format!("Pasta nao encontrada: {}", path.display()));
    }

    #[cfg(target_os = "windows")]
    let mut command = {
        let mut command = Command::new("explorer");
        command.arg(path);
        command
    };

    #[cfg(target_os = "macos")]
    let mut command = {
        let mut command = Command::new("open");
        command.arg(path);
        command
    };

    #[cfg(all(unix, not(target_os = "macos")))]
    let mut command = {
        let mut command = Command::new("xdg-open");
        command.arg(path);
        command
    };

    command
        .spawn()
        .map(|_| ())
        .map_err(|error| format!("Nao foi possivel abrir a pasta: {error}"))
}

fn process_images_blocking(payload: ProcessImagesPayload) -> Result<Vec<WorkerEvent>, String> {
    if payload.images.is_empty() {
        return Err("Nenhuma imagem selecionada.".to_string());
    }

    let project_root = find_project_root()?;
    let python = python_executable(&project_root);
    let output_dir = PathBuf::from(&payload.output_dir);
    std::fs::create_dir_all(&output_dir)
        .map_err(|error| format!("Nao foi possivel criar a pasta de saida: {error}"))?;

    let message = serde_json::json!({
        "type": "process_images",
        "images": payload.images,
        "output_dir": payload.output_dir,
        "server_url": payload.server_url,
        "access_token": payload.access_token,
    });

    let mut child = Command::new(python)
        .arg("-m")
        .arg("worker.stonetag_worker.main")
        .current_dir(project_root)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|error| format!("Nao foi possivel iniciar o worker Python: {error}"))?;

    {
        let stdin = child
            .stdin
            .as_mut()
            .ok_or_else(|| "Nao foi possivel escrever no worker Python.".to_string())?;
        writeln!(stdin, "{message}")
            .map_err(|error| format!("Nao foi possivel enviar imagens ao worker: {error}"))?;
    }

    let output = child
        .wait_with_output()
        .map_err(|error| format!("Worker Python falhou ao finalizar: {error}"))?;

    let stdout = String::from_utf8_lossy(&output.stdout);
    let mut events = Vec::new();
    for line in stdout.lines().filter(|line| !line.trim().is_empty()) {
        let data: Value = serde_json::from_str(line)
            .map_err(|error| format!("Evento invalido do worker: {error}. Linha: {line}"))?;
        events.push(WorkerEvent { data });
    }

    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        return Err(format!("Worker Python encerrou com erro: {stderr}"));
    }

    Ok(events)
}

#[tauri::command]
async fn process_images(payload: ProcessImagesPayload) -> Result<Vec<WorkerEvent>, String> {
    tauri::async_runtime::spawn_blocking(move || process_images_blocking(payload))
        .await
        .map_err(|error| format!("Worker task falhou: {error}"))?
}

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![
            app_version,
            default_output_dir,
            open_path,
            open_url,
            process_images,
            select_images,
            select_output_dir
        ])
        .run(tauri::generate_context!())
        .expect("error while running StoneTag");
}
