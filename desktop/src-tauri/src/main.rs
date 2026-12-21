#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::{
    env,
    io::{BufRead, BufReader, Read, Write},
    path::{Path, PathBuf},
    process::{Command, Stdio},
};

use serde::{Deserialize, Serialize};
use serde_json::Value;
use tauri::ipc::Channel;

#[cfg(target_os = "windows")]
const CREATE_NO_WINDOW: u32 = 0x08000000;

#[derive(Debug, Deserialize)]
struct ProcessImagesPayload {
    images: Vec<String>,
    output_dir: String,
    server_url: String,
    access_token: String,
}

#[derive(Debug, Serialize, Clone)]
struct WorkerEvent {
    #[serde(flatten)]
    data: Value,
}

enum WorkerCommand {
    Sidecar(PathBuf),
    Python { python: String, root: PathBuf },
}

fn is_valid_executable(path: &Path) -> bool {
    let big_enough = std::fs::metadata(path)
        .map(|meta| meta.is_file() && meta.len() >= 64)
        .unwrap_or(false);
    if !big_enough {
        return false;
    }

    // Em Windows, um .exe valido comeca com a assinatura "MZ" (0x4D 0x5A).
    // Sem essa checagem, um arquivo vazio ou corrompido passaria e o spawn
    // falharia com "%1 nao e um aplicativo Win32 valido" (os error 193).
    #[cfg(target_os = "windows")]
    {
        match std::fs::File::open(path) {
            Ok(mut file) => {
                let mut magic = [0u8; 2];
                file.read_exact(&mut magic).is_ok() && &magic == b"MZ"
            }
            Err(_) => false,
        }
    }

    #[cfg(not(target_os = "windows"))]
    {
        true
    }
}

fn find_worker_command() -> Result<WorkerCommand, String> {
    if let Ok(exe) = env::current_exe() {
        if let Some(exe_dir) = exe.parent() {
            for candidate in [
                exe_dir.join("stonetag-worker.exe"),
                exe_dir.join("resources").join("stonetag-worker.exe"),
            ] {
                if is_valid_executable(&candidate) {
                    return Ok(WorkerCommand::Sidecar(candidate));
                }
            }
        }
    }

    if let Ok(worker_exe) = env::var("STONETAG_WORKER_EXE") {
        let path = PathBuf::from(&worker_exe);
        if is_valid_executable(&path) {
            return Ok(WorkerCommand::Sidecar(path));
        }
    }

    let project_root = find_dev_project_root()?;
    let python = dev_python_executable(&project_root);
    Ok(WorkerCommand::Python { python, root: project_root })
}

fn find_dev_project_root() -> Result<PathBuf, String> {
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
        .ok_or_else(|| {
            "Worker nao encontrado. Instale o app corretamente ou configure STONETAG_WORKER_EXE."
                .to_string()
        })
}

fn dev_python_executable(project_root: &Path) -> String {
    if let Ok(python) = env::var("STONETAG_WORKER_PYTHON") {
        return python;
    }

    let venv_python = project_root.join(".venv").join("Scripts").join("python.exe");
    if venv_python.exists() {
        return venv_python.to_string_lossy().to_string();
    }

    "python".to_string()
}

fn build_worker_process(worker_command: &WorkerCommand) -> Result<std::process::Child, String> {
    match worker_command {
        WorkerCommand::Sidecar(exe_path) => {
            let mut cmd = Command::new(exe_path);
            cmd.stdin(Stdio::piped())
                .stdout(Stdio::piped())
                .stderr(Stdio::piped());
            #[cfg(target_os = "windows")]
            {
                use std::os::windows::process::CommandExt;
                cmd.creation_flags(CREATE_NO_WINDOW);
            }
            cmd.spawn()
                .map_err(|error| format!("Nao foi possivel iniciar o worker: {error}"))
        }
        WorkerCommand::Python { python, root } => {
            let mut cmd = Command::new(python);
            cmd.arg("-m")
                .arg("worker.stonetag_worker")
                .current_dir(root)
                .stdin(Stdio::piped())
                .stdout(Stdio::piped())
                .stderr(Stdio::piped());
            #[cfg(target_os = "windows")]
            {
                use std::os::windows::process::CommandExt;
                cmd.creation_flags(CREATE_NO_WINDOW);
            }
            cmd.spawn()
                .map_err(|error| format!("Nao foi possivel iniciar o worker Python: {error}"))
        }
    }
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
        {
            use std::os::windows::process::CommandExt;
            command.creation_flags(CREATE_NO_WINDOW);
        }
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
        {
            use std::os::windows::process::CommandExt;
            command.creation_flags(CREATE_NO_WINDOW);
        }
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

fn run_worker_streaming(
    payload: ProcessImagesPayload,
    on_event: Channel<WorkerEvent>,
) -> Result<(), String> {
    if payload.images.is_empty() {
        return Err("Nenhuma imagem selecionada.".to_string());
    }

    let worker_command = find_worker_command()?;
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

    let mut child = build_worker_process(&worker_command)?;

    {
        let stdin = child
            .stdin
            .as_mut()
            .ok_or_else(|| "Nao foi possivel escrever no worker.".to_string())?;
        writeln!(stdin, "{message}")
            .map_err(|error| format!("Nao foi possivel enviar imagens ao worker: {error}"))?;
    }

    // Close stdin so the worker's `for line in sys.stdin` loop exits after the single message.
    drop(child.stdin.take());

    let stdout = child
        .stdout
        .take()
        .ok_or_else(|| "Worker sem stdout.".to_string())?;
    let stderr = child
        .stderr
        .take()
        .ok_or_else(|| "Worker sem stderr.".to_string())?;

    let stderr_handle = std::thread::spawn(move || {
        let mut buffer = String::new();
        let _ = BufReader::new(stderr).read_to_string(&mut buffer);
        buffer
    });

    for line in BufReader::new(stdout).lines() {
        let line = line.map_err(|error| format!("Erro lendo worker: {error}"))?;
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }

        match serde_json::from_str::<Value>(trimmed) {
            Ok(data) => {
                let _ = on_event.send(WorkerEvent { data });
            }
            Err(error) => {
                let _ = on_event.send(WorkerEvent {
                    data: serde_json::json!({
                        "type": "error",
                        "message": format!("Linha invalida do worker: {error}. Linha: {trimmed}"),
                    }),
                });
            }
        }
    }

    let status = child
        .wait()
        .map_err(|error| format!("Worker falhou ao finalizar: {error}"))?;

    let stderr_text = stderr_handle.join().unwrap_or_default();

    if !status.success() {
        let detail = if stderr_text.trim().is_empty() {
            format!("codigo {}", status.code().unwrap_or(-1))
        } else {
            stderr_text.trim().to_string()
        };
        return Err(format!("Worker encerrou com erro: {detail}"));
    }

    Ok(())
}

#[tauri::command]
async fn process_images(
    payload: ProcessImagesPayload,
    on_event: Channel<WorkerEvent>,
) -> Result<(), String> {
    tauri::async_runtime::spawn_blocking(move || run_worker_streaming(payload, on_event))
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
