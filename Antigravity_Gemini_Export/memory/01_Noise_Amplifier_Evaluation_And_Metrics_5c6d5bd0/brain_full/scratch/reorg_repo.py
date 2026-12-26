import shutil
import subprocess
import zipfile
from pathlib import Path

REPO = Path(r"C:\Projects\JEF2140_Noise_Ampilfer")
BACKUP_ZIP = Path(r"C:\Projects\JEF2140_Simulation_BACKUP_20261219.zip")
SIM = REPO / "Simulation"
MODELS = SIM / "models"
NVG = SIM / "No_Virtual_GND"
ARCHIVE = SIM / "archive"
ARCHIVE_ZIP = ARCHIVE / "LTspice_deprecated_20261219.zip"

MODEL_EXTS = {".lib", ".asy", ".mdl"}
MODEL_TXTS = {"BC847.txt", "opa2822.txt"}

ASY_PATH_FIXES = {
    "BAV199.asy": "BAV199.lib",
    "BC847.asy": "BC847.txt",
    "JFE150.asy": "jfe150.lib",
    "OPA2822.asy": "opa2822.txt",
    "OPA855.asy": "opa855_a.lib",
}


def run_git(*args):
    res = subprocess.run(["git", *args], cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed:\n{res.stderr}\n{res.stdout}")
    return res.stdout.strip()


def extract_zip_member(zf: zipfile.ZipFile, member: str, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(zf.read(member))


def is_model_file(name: str) -> bool:
    p = Path(name)
    return p.suffix.lower() in MODEL_EXTS or p.name in MODEL_TXTS


def write_models_from_backup(zf: zipfile.ZipFile, jfex_source_folder: str):
    MODELS.mkdir(parents=True, exist_ok=True)
    src_prefix = "Simulation/No_Virtual_GND/新方案_三路分级后级_100k_1M_10M/"
    for info in zf.infolist():
        if info.filename.startswith(src_prefix) and not info.is_dir():
            rel = info.filename[len(src_prefix):]
            if "/" in rel:
                continue
            if is_model_file(rel):
                dest = MODELS / rel
                extract_zip_member(zf, info.filename, dest)
                # Fix hardcoded absolute paths inside 5 .asy files
                if rel in ASY_PATH_FIXES:
                    txt = dest.read_text(encoding="utf-8", errors="replace")
                    new_lines = []
                    for line in txt.splitlines():
                        if line.startswith("SYMATTR ModelFile "):
                            new_lines.append(f"SYMATTR ModelFile {ASY_PATH_FIXES[rel]}")
                        else:
                            new_lines.append(line)
                    dest.write_text("\n".join(new_lines) + "\n", encoding="utf-8")

    # Apply the exact jfex140.lib for this branch (KF=0.2e-18 vs KF=0.04e-18)
    jfex_member = f"Simulation/No_Virtual_GND/{jfex_source_folder}/jfex140.lib"
    extract_zip_member(zf, jfex_member, MODELS / "jfex140.lib")

    # Write models/README.md
    (MODELS / "README.md").write_text(
        """# 共享 LTspice 模型库 (`Simulation/models/`)

本目录是整个工程唯一的器件模型与符号库，所有仿真版本分支共用，不再按实验文件夹重复复制。

## 重要说明
1. **已修复的绝对路径**：`BAV199.asy`、`BC847.asy`、`JFE150.asy`、`OPA2822.asy`、`OPA855.asy` 原先硬编码指向已归档的 `Simulation/LTspice/`，现已改为相对同目录的文件名。
2. **`jfex140.lib` 的版本差异**：
   - `sim/v1-supply-change`、`sim/v2-no-out4` 保留当时的 `KF=0.2e-18`；
   - `sim/v3-low-id-high-rd`、`sim/v4-psrr-measure`、`sim/v5-3branch`（及 `main`）使用 `KF=0.04e-18`。
3. **在 LTspice GUI 中打开 `.asc` 原理图前（只需配置一次）**：
   - 打开 `Settings` → `Sym. & Lib. Search Paths`；
   - 将本目录绝对路径（例如 `C:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\models`）加入 **Symbol Search Path** 和 **Library Search Path**。
4. **运行 `.cir` 网表**：
   - 已全部使用相对路径 `.lib ..\\models\\...`（测试子目录为 `..\\..\\..\\models\\...`），无需任何额外配置即可直接运行。
""",
        encoding="utf-8",
    )


def clear_nvg():
    if NVG.exists():
        shutil.rmtree(NVG)
    NVG.mkdir(parents=True, exist_ok=True)


def extract_design_files(zf: zipfile.ZipFile, folder_name: str):
    clear_nvg()
    prefix = f"Simulation/No_Virtual_GND/{folder_name}/"
    for info in zf.infolist():
        if info.filename.startswith(prefix) and not info.is_dir():
            rel = info.filename[len(prefix):]
            if "/" in rel:
                continue
            if is_model_file(rel):
                continue
            if Path(rel).suffix.lower() in (".raw", ".log", ".db", ".plt"):
                continue
            extract_zip_member(zf, info.filename, NVG / rel)


def fix_cir_paths(cir_path: Path, models_rel: str, bias_rel: str = None):
    lines = cir_path.read_text(encoding="utf-8").splitlines()
    out = []
    for line in lines:
        if line.startswith(".lib C:\\Users\\16879\\"):
            out.append("* removed hardcoded user-specific standard.jft path (MMBFJ309 is defined inline)")
        elif line.startswith(".lib "):
            raw_target = line.split(None, 1)[1].strip()
            name = Path(raw_target.replace("\\", "/")).name
            out.append(f".lib {models_rel}\\{name}")
        elif bias_rel and line.startswith(".loadbias "):
            raw_target = line.split(None, 1)[1].strip()
            name = Path(raw_target.replace("\\", "/")).name
            out.append(f".loadbias {bias_rel}\\{name}")
        else:
            out.append(line)
    cir_path.write_text("\n".join(out) + "\n", encoding="utf-8")


def update_gitignore():
    gi = REPO / ".gitignore"
    txt = gi.read_text(encoding="utf-8")
    additions = []
    if "*.db" not in txt:
        additions.append("*.db")
    if "!Simulation/archive/*.zip" not in txt:
        additions.append("!Simulation/archive/*.zip")
    if additions:
        gi.write_text(txt.rstrip() + "\n" + "\n".join(additions) + "\n", encoding="utf-8")


def update_psrr_test_dir(zf: zipfile.ZipFile):
    src_prefix = "Simulation/No_Virtual_GND/新方案_PSRR_JFET失配扫描/"
    dst_dir = NVG / "tests" / "psrr_jfet_mismatch"
    dst_dir.mkdir(parents=True, exist_ok=True)
    for info in zf.infolist():
        if info.filename.startswith(src_prefix) and not info.is_dir():
            rel = info.filename[len(src_prefix):]
            if rel.startswith("__pycache__/") or Path(rel).suffix.lower() in (".db", ".raw", ".log"):
                continue
            extract_zip_member(zf, info.filename, dst_dir / rel)

    # Fix paths in PSRR_JFET_Mismatch_WorstCase.cir
    fix_cir_paths(dst_dir / "PSRR_JFET_Mismatch_WorstCase.cir", r"..\..\..\models", r"..\..")

    # Fix paths in run_psrr_mismatch_sweep.py
    py_path = dst_dir / "run_psrr_mismatch_sweep.py"
    py_txt = py_path.read_text(encoding="utf-8")
    py_txt = py_txt.replace(
        r'THIS_DIR = Path(r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\新方案_PSRR_JFET失配扫描")',
        'THIS_DIR = Path(__file__).resolve().parent',
    )
    py_txt = py_txt.replace(
        r'SHARED_DIR = Path(r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\新方案_三路分级后级_100k_1M_10M")',
        'SHARED_DIR = THIS_DIR.parent.parent\nMODELS_DIR = SHARED_DIR.parent / "models"',
    )
    py_txt = py_txt.replace(
        r'REL_SHARED = r"..\新方案_三路分级后级_100k_1M_10M"',
        r'REL_MODELS = r"..\..\..\models"' + "\n" + r'REL_BIAS = r"..\.."',
    )
    py_txt = py_txt.replace(
        'out.append(f".lib {REL_SHARED}\\\\{libname}")',
        'out.append(f".lib {REL_MODELS}\\\\{Path(libname.replace(\'\\\\\', \'/\')).name}")',
    )
    py_txt = py_txt.replace(
        'out.append(f".loadbias {REL_SHARED}\\\\{biasname}")',
        'out.append(f".loadbias {REL_BIAS}\\\\{Path(biasname.replace(\'\\\\\', \'/\')).name}")',
    )
    # Also clean up *.db files generated by LTspice 24.1 in runner
    py_txt = py_txt.replace(
        'for ext in (".cir", ".raw", ".op.raw", ".log"):',
        'for ext in (".cir", ".raw", ".op.raw", ".log", ".db"):',
    )
    py_path.write_text(py_txt, encoding="utf-8")

    # Update path note in PSRR_MISMATCH_RESULTS.md
    md_path = dst_dir / "PSRR_MISMATCH_RESULTS.md"
    md_txt = md_path.read_text(encoding="utf-8")
    md_txt = md_txt.replace(
        r"`..\新方案_三路分级后级_100k_1M_10M\`",
        r"`..\..\..\models\`（模型）与 `..\..\3V_VGND_JFET_FILTER_BJT.txt`（工作点）",
    )
    md_path.write_text(md_txt, encoding="utf-8")


def main():
    assert BACKUP_ZIP.exists(), "Backup zip missing!"
    assert ARCHIVE_ZIP.exists(), "Archive zip missing!"

    # Ensure we start cleanly from backup/pre-reorg-20261219 on a new branch sim/v1-supply-change
    # (All working-tree edits & untracked simulation files are already inside BACKUP_ZIP)
    run_git("checkout", "-f", "-B", "sim/v1-supply-change", "backup/pre-reorg-20261219")

    with zipfile.ZipFile(BACKUP_ZIP, "r") as zf:
        # Step 1: v1 (base reorg: archive LTspice, create models/, update .gitignore, v1 design)
        update_gitignore()
        if (SIM / "LTspice").exists():
            shutil.rmtree(SIM / "LTspice")
        write_models_from_backup(zf, "粗改供电电源")
        extract_design_files(zf, "粗改供电电源")
        run_git("add", "-A")
        run_git(
            "commit",
            "-m",
            "sim(v1): archive deprecated LTspice, centralize models/ (KF=0.2e-18), version 粗改供电电源",
        )
        print("Committed sim/v1-supply-change:", run_git("rev-parse", "--short", "HEAD"))

        # Step 2: v2 (取消同相放大OUT4)
        run_git("checkout", "-B", "sim/v2-no-out4")
        write_models_from_backup(zf, "粗改供电电源_取消同相放大OUT4")
        extract_design_files(zf, "粗改供电电源_取消同相放大OUT4")
        run_git("add", "-A")
        run_git("commit", "-m", "sim(v2): 粗改供电电源_取消同相放大OUT4 (KF=0.2e-18)")
        print("Committed sim/v2-no-out4:", run_git("rev-parse", "--short", "HEAD"))

        # Step 3: v3 (减小jfet电流，提高Rd)
        run_git("checkout", "-B", "sim/v3-low-id-high-rd")
        write_models_from_backup(zf, "粗改供电电源_减小jfet电流，提高Rd")
        extract_design_files(zf, "粗改供电电源_减小jfet电流，提高Rd")
        run_git("add", "-A")
        run_git("commit", "-m", "sim(v3): 粗改供电电源_减小jfet电流，提高Rd (KF=0.04e-18)")
        print("Committed sim/v3-low-id-high-rd:", run_git("rev-parse", "--short", "HEAD"))

        # Step 4: v4 (减小jfet电流，提高Rd_测量PSRR)
        run_git("checkout", "-B", "sim/v4-psrr-measure")
        write_models_from_backup(zf, "粗改供电电源_减小jfet电流，提高Rd_测量PSRR")
        extract_design_files(zf, "粗改供电电源_减小jfet电流，提高Rd_测量PSRR")
        run_git("add", "-A")
        run_git("commit", "-m", "sim(v4): 粗改供电电源_减小jfet电流，提高Rd_测量PSRR (KF=0.04e-18)")
        print("Committed sim/v4-psrr-measure:", run_git("rev-parse", "--short", "HEAD"))

        # Step 5: v5 (新方案：三路分级后级 100k/1M/10M + 噪声拆解 + PSRR JFET失配扫描)
        run_git("checkout", "-B", "sim/v5-3branch")
        write_models_from_backup(zf, "新方案_三路分级后级_100k_1M_10M")
        extract_design_files(zf, "新方案_三路分级后级_100k_1M_10M")
        for cir_name in (
            "New_3Branch_100k_1M_10M.cir",
            "New_3Branch_with_7V_RC_Filter.cir",
            "New_3Branch_Noise_Breakdown.cir",
        ):
            fix_cir_paths(NVG / cir_name, r"..\models")
        update_psrr_test_dir(zf)

        # Update README.md with new paths + branch index note
        rm = NVG / "README.md"
        rm_txt = rm.read_text(encoding="utf-8")
        rm_txt = rm_txt.replace(
            "本目录基于 `粗改供电电源_减小jfet电流，提高Rd_测量PSRR` 的双路并联 `JFE2140 + Cascode + OPA161x` 前端重构，**未修改原工程目录**。",
            "本分支 (`sim/v5-3branch` / `main`) 为双路并联 `JFE2140 + Cascode + OPA161x` 前端 + 三路分级后级重构方案。\n\n"
            "> **目录与分支说明**：共享模型库已归一至 `Simulation/models/`，废弃旧方案已归档至 `Simulation/archive/LTspice_deprecated_20261219.zip`。"
            "历史版本分支：`backup/pre-reorg-20261219`、`sim/v1-supply-change`、`sim/v2-no-out4`、`sim/v3-low-id-high-rd`、`sim/v4-psrr-measure`、`sim/v5-3branch`。",
        )
        rm.write_text(rm_txt, encoding="utf-8")

        run_git("add", "-A")
        run_git("commit", "-m", "sim(v5): 新方案 三路分级后级 100k/1M/10M + 噪声拆解 + PSRR失配扫描 (shared models/)")
        print("Committed sim/v5-3branch:", run_git("rev-parse", "--short", "HEAD"))

    # Switch main to sim/v5-3branch cleanly (no history rewrite on backup branch!)
    run_git("checkout", "main")
    run_git("merge", "--ff-only", "sim/v5-3branch")
    print("Fast-forwarded main to:", run_git("rev-parse", "--short", "HEAD"))


if __name__ == "__main__":
    main()
