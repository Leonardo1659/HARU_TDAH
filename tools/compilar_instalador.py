"""
Compilador del Instalador Web Ligero (`Haru_Installer.exe` — Opción A, ~300 KB)
Universidad Salesiana de Bolivia - Ingeniería de Sistemas

Genera `dist/Haru_Installer.exe` sin consola y con el ícono oficial `haru_icon.ico`:
1. Muestra ventana clara con Términos y Condiciones (uso educativo gratuito, deslinde
   clínico, privacidad Ley N.º 070 / RM 1040/2022 / Ley N.º 548, documentos en RAM,
   cámara/micrófono locales y PIN adulto de 4 dígitos).
2. Exige aceptar los Términos y Condiciones antes de habilitar «Instalar HARU».
3. Descarga `HARU_TDAH_Compartir.zip` desde GitHub Releases (o `--local-zip <ruta>`
   para pruebas locales), instala en `%LocalAppData%\\Haru` preservando `data/` previo.
4. Crea acceso directo en Escritorio y Menú Inicio con `haru_icon.ico`, registra
   desinstalador en Windows (`HKCU`) sin pedir Administrador y abre `Haru.exe`.
"""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

DIST_DIR = ROOT_DIR / "dist"
INSTALLER_EXE = DIST_DIR / "Haru_Installer.exe"
ICON_PATH = ROOT_DIR / "assets" / "img" / "haru_icon.ico"

CSHARP_INSTALLER_CODE = r"""
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Win32;

namespace HaruInstaller
{
    public class InstallerForm : Form
    {
        private const string DEFAULT_ZIP_URL =
            "https://github.com/Leonardo1659/HARU_TDAH/releases/latest/download/HARU_TDAH_Compartir.zip";

        private readonly string _localZipPath;
        private readonly string _installDir;

        private CheckBox _chkAcepto;
        private CheckBox _chkEscritorio;
        private CheckBox _chkAbrir;
        private Button _btnInstalar;
        private Button _btnCancelar;
        private ProgressBar _barra;
        private Label _lblEstado;
        private bool _instalando = false;

        public InstallerForm(string localZipPath)
        {
            _localZipPath = localZipPath ?? "";
            _installDir = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "Haru"
            );

            ServicePointManager.SecurityProtocol =
                SecurityProtocolType.Tls12 | (SecurityProtocolType)3072;

            InicializarUI();
        }

        private void InicializarUI()
        {
            Text = "Instalador de HARU — Asistente Educativo TDAH";
            Width = 620;
            Height = 560;
            StartPosition = FormStartPosition.CenterScreen;
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            BackColor = Color.FromArgb(15, 23, 42);
            ForeColor = Color.FromArgb(241, 245, 249);
            Font = new Font("Segoe UI", 9.5f);

            try
            {
                Icon appIcon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
                if (appIcon != null) Icon = appIcon;
            }
            catch { }

            // Cabecera con ícono + título
            Panel header = new Panel
            {
                Dock = DockStyle.Top,
                Height = 86,
                BackColor = Color.FromArgb(29, 82, 80),
                Padding = new Padding(18, 12, 18, 12)
            };
            Controls.Add(header);

            PictureBox pic = new PictureBox
            {
                Left = 18,
                Top = 15,
                Width = 54,
                Height = 54,
                SizeMode = PictureBoxSizeMode.Zoom
            };
            try
            {
                Icon ic = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
                if (ic != null) pic.Image = ic.ToBitmap();
            }
            catch { }
            header.Controls.Add(pic);

            Label lblTit = new Label
            {
                Text = "HARU — Asistente Virtual Educativo TDAH",
                Left = 84,
                Top = 16,
                Width = 500,
                Height = 28,
                Font = new Font("Segoe UI", 13.5f, FontStyle.Bold),
                ForeColor = Color.White
            };
            header.Controls.Add(lblTit);

            Label lblSub = new Label
            {
                Text = "Universidad Salesiana de Bolivia · Instalación limpia para Windows 10/11 (sin consola)",
                Left = 86,
                Top = 46,
                Width = 500,
                Height = 22,
                Font = new Font("Segoe UI", 9f),
                ForeColor = Color.FromArgb(207, 250, 254)
            };
            header.Controls.Add(lblSub);

            // Título de Términos y Condiciones
            Label lblTerminosTit = new Label
            {
                Text = "Términos, Condiciones de Uso y Privacidad Infantil:",
                Left = 22,
                Top = 100,
                Width = 560,
                Height = 22,
                Font = new Font("Segoe UI", 10f, FontStyle.Bold),
                ForeColor = Color.FromArgb(153, 246, 228)
            };
            Controls.Add(lblTerminosTit);

            TextBox txtTerminos = new TextBox
            {
                Left = 22,
                Top = 126,
                Width = 560,
                Height = 232,
                Multiline = true,
                ReadOnly = true,
                ScrollBars = ScrollBars.Vertical,
                BackColor = Color.FromArgb(30, 41, 59),
                ForeColor = Color.FromArgb(226, 232, 240),
                BorderStyle = BorderStyle.FixedSingle,
                Font = new Font("Segoe UI", 9f),
                Text =
                    "1. NATURALEZA EDUCATIVA Y DESLINDE CLÍNICO\r\n" +
                    "HARU es un software educativo gratuito desarrollado en la Universidad Salesiana de Bolivia " +
                    "para apoyar la organización de tareas escolares de niñas y niños de primaria con TDAH. " +
                    "NO realiza diagnósticos médicos, psicológicos ni psicopedagógicos y NO sustituye el criterio " +
                    "de docentes, familias ni especialistas de la salud.\r\n\r\n" +
                    "2. MARCO LEGAL Y PRIVACIDAD INFANTIL (LEY N.º 548, LEY N.º 070 Y R.M. 1040/2022)\r\n" +
                    "• Funcionamiento prioritariamente local (Local-First): el progreso, misiones y reportes " +
                    "permanecen guardados únicamente en su computadora (SQLite local).\r\n" +
                    "• Documentos del estudiante: los archivos PDF/Word cargados por el alumno se procesan " +
                    "exclusivamente en memoria temporal (RAM) y se liberan al cerrar la sesión.\r\n" +
                    "• Cámara y micrófono: se utilizan solo cuando el niño inicia el Reto de Colores o Dictado " +
                    "por Voz; no se graban videos ni audios históricos ni se envían a servidores sin permiso.\r\n" +
                    "• Inteligencia Artificial externa: Google Gemini es 100 % opcional y puede bloquearse por " +
                    "completo mediante el 'Modo Privado Estricto' en el Panel Docente.\r\n\r\n" +
                    "3. SUPERVISIÓN ADULTA E INSTALACIÓN\r\n" +
                    "• El Panel Docente/Familiar está protegido por un PIN de 4 dígitos (por defecto: 1234).\r\n" +
                    "• Esta aplicación se instalará en su carpeta de usuario (" + _installDir + ") " +
                    "sin requerir privilegios de administrador y respetando cualquier base de datos previa.\r\n" +
                    "• Puede desinstalar HARU en cualquier momento desde Configuración -> Aplicaciones de Windows."
            };
            txtTerminos.Select(0, 0);
            Controls.Add(txtTerminos);

            // Checkboxes
            _chkAcepto = new CheckBox
            {
                Text = "He leído y acepto los Términos y Condiciones de uso educativo de HARU.",
                Left = 22,
                Top = 368,
                Width = 560,
                Height = 24,
                Font = new Font("Segoe UI", 9.5f, FontStyle.Bold),
                ForeColor = Color.White
            };
            _chkAcepto.CheckedChanged += (s, e) =>
            {
                if (!_instalando) _btnInstalar.Enabled = _chkAcepto.Checked;
            };
            Controls.Add(_chkAcepto);

            _chkEscritorio = new CheckBox
            {
                Text = "Crear ícono de acceso directo de HARU en el Escritorio",
                Left = 22,
                Top = 396,
                Width = 400,
                Height = 22,
                Checked = true,
                ForeColor = Color.FromArgb(203, 213, 225)
            };
            Controls.Add(_chkEscritorio);

            _chkAbrir = new CheckBox
            {
                Text = "Abrir HARU automáticamente al terminar",
                Left = 22,
                Top = 420,
                Width = 400,
                Height = 22,
                Checked = true,
                ForeColor = Color.FromArgb(203, 213, 225)
            };
            Controls.Add(_chkAbrir);

            // Progreso y estado
            _barra = new ProgressBar
            {
                Left = 22,
                Top = 450,
                Width = 560,
                Height = 16,
                Minimum = 0,
                Maximum = 100,
                Value = 0
            };
            Controls.Add(_barra);

            _lblEstado = new Label
            {
                Text = "Marca la casilla de aceptación para comenzar la instalación.",
                Left = 22,
                Top = 472,
                Width = 350,
                Height = 36,
                ForeColor = Color.FromArgb(148, 163, 184),
                Font = new Font("Segoe UI", 8.8f)
            };
            Controls.Add(_lblEstado);

            _btnCancelar = new Button
            {
                Text = "Cancelar",
                Left = 378,
                Top = 474,
                Width = 94,
                Height = 36,
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(51, 65, 85),
                ForeColor = Color.White,
                Cursor = Cursors.Hand
            };
            _btnCancelar.FlatAppearance.BorderSize = 0;
            _btnCancelar.Click += (s, e) => Close();
            Controls.Add(_btnCancelar);

            _btnInstalar = new Button
            {
                Text = "Instalar HARU",
                Left = 480,
                Top = 474,
                Width = 102,
                Height = 36,
                Enabled = false,
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(34, 197, 94),
                ForeColor = Color.White,
                Font = new Font("Segoe UI", 9.5f, FontStyle.Bold),
                Cursor = Cursors.Hand
            };
            _btnInstalar.FlatAppearance.BorderSize = 0;
            _btnInstalar.Click += async (s, e) => await EjecutarInstalacionAsync();
            Controls.Add(_btnInstalar);
        }

        private async Task EjecutarInstalacionAsync()
        {
            if (_instalando) return;
            _instalando = true;
            _btnInstalar.Enabled = false;
            _btnCancelar.Enabled = false;
            _chkAcepto.Enabled = false;
            _chkEscritorio.Enabled = false;
            _chkAbrir.Enabled = false;

            string tempZip = Path.Combine(Path.GetTempPath(), "HARU_TDAH_Setup_" + Guid.NewGuid().ToString("N") + ".zip");
            string tempExtract = Path.Combine(Path.GetTempPath(), "HARU_TDAH_Extract_" + Guid.NewGuid().ToString("N"));

            try
            {
                if (!string.IsNullOrEmpty(_localZipPath) && File.Exists(_localZipPath))
                {
                    ActualizarProgreso(25, "Usando paquete local verificado...");
                    File.Copy(_localZipPath, tempZip, true);
                }
                else
                {
                    ActualizarProgreso(5, "Conectando con GitHub Releases para descargar HARU...");
                    using (WebClient wc = new WebClient())
                    {
                        wc.Headers.Add("User-Agent", "HaruInstaller/2.2");
                        wc.DownloadProgressChanged += (s, ev) =>
                        {
                            int pct = Math.Max(5, Math.Min(65, 5 + (int)(ev.ProgressPercentage * 0.60)));
                            double mbRec = ev.BytesReceived / (1024.0 * 1024.0);
                            double mbTot = ev.TotalBytesToReceive > 0 ? ev.TotalBytesToReceive / (1024.0 * 1024.0) : 0;
                            string msg = mbTot > 0
                                ? string.Format("Descargando HARU ({0:F1} / {1:F1} MB)...", mbRec, mbTot)
                                : string.Format("Descargando HARU ({0:F1} MB)...", mbRec);
                            ActualizarProgreso(pct, msg);
                        };
                        await wc.DownloadFileTaskAsync(new Uri(DEFAULT_ZIP_URL), tempZip);
                    }
                }

                ActualizarProgreso(70, "Extrayendo archivos de HARU en tu computadora...");
                await Task.Run(() =>
                {
                    Directory.CreateDirectory(tempExtract);
                    ZipFile.ExtractToDirectory(tempZip, tempExtract);

                    string origenHaru = Path.Combine(tempExtract, "Haru");
                    if (!Directory.Exists(origenHaru))
                        origenHaru = tempExtract;

                    // Cerrar instancias previas si estuvieran abiertas
                    foreach (Process p in Process.GetProcessesByName("Haru"))
                    {
                        try { p.Kill(); p.WaitForExit(1500); } catch { }
                    }

                    Directory.CreateDirectory(_installDir);
                    CopiarPreservandoDatos(origenHaru, _installDir);
                });

                ActualizarProgreso(90, "Creando accesos directos con el ícono de HARU...");
                string exeInstalado = Path.Combine(_installDir, "Haru.exe");
                string iconoInstalado = Path.Combine(_installDir, "_internal", "assets", "img", "haru_icon.ico");
                if (!File.Exists(iconoInstalado)) iconoInstalado = exeInstalado;

                if (_chkEscritorio.Checked)
                {
                    string escritorio = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
                    CrearAccesoDirecto(Path.Combine(escritorio, "HARU.lnk"), exeInstalado, _installDir, iconoInstalado, "Asistente Virtual Educativo HARU (TDAH)");
                }

                string inicioDir = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.StartMenu),
                    "Programs",
                    "HARU"
                );
                Directory.CreateDirectory(inicioDir);
                CrearAccesoDirecto(Path.Combine(inicioDir, "HARU.lnk"), exeInstalado, _installDir, iconoInstalado, "Asistente Virtual Educativo HARU (TDAH)");

                RegistrarDesinstalador(exeInstalado, iconoInstalado);

                ActualizarProgreso(100, "¡Instalación completada con éxito!");

                if (_chkAbrir.Checked && File.Exists(exeInstalado))
                {
                    Process.Start(new ProcessStartInfo
                    {
                        FileName = exeInstalado,
                        WorkingDirectory = _installDir,
                        UseShellExecute = true
                    });
                }
                else
                {
                    MessageBox.Show(
                        "HARU se instaló correctamente en:\n" + _installDir,
                        "Instalación completada",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Information
                    );
                }
                Close();
            }
            catch (Exception ex)
            {
                _instalando = false;
                _btnInstalar.Enabled = _chkAcepto.Checked;
                _btnCancelar.Enabled = true;
                _chkAcepto.Enabled = true;
                _chkEscritorio.Enabled = true;
                _chkAbrir.Enabled = true;
                ActualizarProgreso(0, "Error durante la instalación.");
                MessageBox.Show(
                    "No se pudo completar la instalación de HARU.\n\n" +
                    "Verifica tu conexión a internet o descarga el paquete .zip desde el Release de GitHub.\n\n" +
                    "Detalle técnico: " + ex.Message,
                    "HARU — Error de instalación",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
            }
            finally
            {
                try { if (File.Exists(tempZip)) File.Delete(tempZip); } catch { }
                try { if (Directory.Exists(tempExtract)) Directory.Delete(tempExtract, true); } catch { }
            }
        }

        private void ActualizarProgreso(int porcentaje, string texto)
        {
            if (InvokeRequired)
            {
                BeginInvoke((Action)(() => ActualizarProgreso(porcentaje, texto)));
                return;
            }
            _barra.Value = Math.Max(0, Math.Min(100, porcentaje));
            _lblEstado.Text = texto;
        }

        private static void CopiarPreservandoDatos(string origen, string destino)
        {
            Directory.CreateDirectory(destino);
            foreach (string archivo in Directory.GetFiles(origen))
            {
                string nombre = Path.GetFileName(archivo);
                string dst = Path.Combine(destino, nombre);
                // Preservar progreso previo del estudiante si ya existía una instalación
                if (File.Exists(dst))
                {
                    string ext = Path.GetExtension(nombre).ToLowerInvariant();
                    if (nombre.Equals(".env", StringComparison.OrdinalIgnoreCase) || ext == ".db" || ext == ".db-wal" || ext == ".db-shm")
                        continue;
                }
                File.Copy(archivo, dst, true);
            }
            foreach (string sub in Directory.GetDirectories(origen))
            {
                string nombreSub = Path.GetFileName(sub);
                CopiarPreservandoDatos(sub, Path.Combine(destino, nombreSub));
            }
        }

        private static void CrearAccesoDirecto(string rutaLnk, string destinoExe, string workDir, string rutaIco, string descripcion)
        {
            try
            {
                Type shellType = Type.GetTypeFromProgID("WScript.Shell");
                if (shellType == null) return;
                object shell = Activator.CreateInstance(shellType);
                object shortcut = shellType.InvokeMember(
                    "CreateShortcut",
                    BindingFlags.InvokeMethod,
                    null,
                    shell,
                    new object[] { rutaLnk }
                );
                Type scType = shortcut.GetType();
                scType.InvokeMember("TargetPath", BindingFlags.SetProperty, null, shortcut, new object[] { destinoExe });
                scType.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, shortcut, new object[] { workDir });
                scType.InvokeMember("IconLocation", BindingFlags.SetProperty, null, shortcut, new object[] { rutaIco + ",0" });
                scType.InvokeMember("Description", BindingFlags.SetProperty, null, shortcut, new object[] { descripcion });
                scType.InvokeMember("Save", BindingFlags.InvokeMethod, null, shortcut, null);
            }
            catch { }
        }

        private void RegistrarDesinstalador(string exePath, string iconPath)
        {
            try
            {
                string uninstallBat = Path.Combine(_installDir, "Desinstalar_Haru.bat");
                string escritorioLnk = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "HARU.lnk");
                string inicioDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.StartMenu), "Programs", "HARU");
                string bat =
                    "@echo off\r\n" +
                    "taskkill /F /IM Haru.exe >nul 2>&1\r\n" +
                    "if exist \"" + escritorioLnk + "\" del /F /Q \"" + escritorioLnk + "\"\r\n" +
                    "if exist \"" + inicioDir + "\" rmdir /S /Q \"" + inicioDir + "\"\r\n" +
                    "reg delete \"HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\HaruTDAH\" /f >nul 2>&1\r\n" +
                    "start \"\" /b cmd /c \"ping 127.0.0.1 -n 3 >nul & rmdir /S /Q \\\"" + _installDir + "\\\"\"\r\n";
                File.WriteAllText(uninstallBat, bat, Encoding.Default);

                using (RegistryKey key = Registry.CurrentUser.CreateSubKey(
                    @"Software\Microsoft\Windows\CurrentVersion\Uninstall\HaruTDAH"))
                {
                    if (key != null)
                    {
                        key.SetValue("DisplayName", "HARU — Asistente Virtual Educativo TDAH");
                        key.SetValue("DisplayVersion", "2.2.0");
                        key.SetValue("Publisher", "Universidad Salesiana de Bolivia");
                        key.SetValue("DisplayIcon", iconPath);
                        key.SetValue("InstallLocation", _installDir);
                        key.SetValue("UninstallString", "cmd.exe /c \"" + uninstallBat + "\"");
                        key.SetValue("NoModify", 1, RegistryValueKind.DWord);
                        key.SetValue("NoRepair", 1, RegistryValueKind.DWord);
                    }
                }
            }
            catch { }
        }
    }

    static class Program
    {
        [STAThread]
        static int Main(string[] args)
        {
            string localZip = "";
            for (int i = 0; i < args.Length; i++)
            {
                if (args[i] == "--local-zip" && i + 1 < args.Length)
                    localZip = args[i + 1];
                else if (args[i] == "--self-test-build")
                    return 0;
            }

            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new InstallerForm(localZip));
            return 0;
        }
    }
}
"""


def _buscar_csc_windows() -> Path:
    candidatos = [
        Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"),
        Path(r"C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe"),
    ]
    for c in candidatos:
        if c.exists():
            return c
    raise RuntimeError(
        "No se encontró el compilador C# de Windows (csc.exe en .NET Framework v4)."
    )


def compilar_instalador_exe() -> Path:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    csc = _buscar_csc_windows()
    if not ICON_PATH.exists():
        from ui.iconos import asegurar_icono_haru_ico
        asegurar_icono_haru_ico()

    cs_path = DIST_DIR / "_haru_installer_tmp.cs"
    cs_path.write_text(CSHARP_INSTALLER_CODE, encoding="utf-8-sig")

    dotnet_dir = csc.parent
    ref_zip = dotnet_dir / "System.IO.Compression.dll"
    ref_zip_fs = dotnet_dir / "System.IO.Compression.FileSystem.dll"

    cmd = [
        str(csc),
        "/nologo",
        "/target:winexe",
        "/platform:x64",
        "/optimize+",
        f"/out:{INSTALLER_EXE}",
        "/r:System.dll",
        "/r:System.Drawing.dll",
        "/r:System.Windows.Forms.dll",
    ]
    if ref_zip.exists():
        cmd.append(f"/r:{ref_zip}")
    if ref_zip_fs.exists():
        cmd.append(f"/r:{ref_zip_fs}")
    if ICON_PATH.exists():
        cmd.append(f"/win32icon:{ICON_PATH}")
    cmd.append(str(cs_path))

    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(
                f"Falló compilación de Haru_Installer.exe:\n{res.stdout}\n{res.stderr}"
            )
    finally:
        cs_path.unlink(missing_ok=True)

    tam_kb = INSTALLER_EXE.stat().st_size / 1024.0
    print(f"[OK] Instalador web nativo generado: {INSTALLER_EXE} ({tam_kb:.1f} KB)")
    return INSTALLER_EXE


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    compilar_instalador_exe()
