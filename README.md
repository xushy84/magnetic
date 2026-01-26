# Multiferroic-Pipeline (Optimized)

请先阅读 README 内的快速开始与配置说明。

## 流水线总览（编号步骤）

所有步骤围绕 `results/tables/master.csv` 展开，步骤只新增/更新自己的字段，并保持 `runs/` 只存放计算目录。

| 步骤 | 脚本 | 输入 | 输出 | 关键产物 |
| --- | --- | --- | --- | --- |
| 00 | `scripts/00_screen_structures.py` | `data/` 下 CIF | `results/step00_screen.csv` + `results/tables/master.csv` | 初筛字段（对称性/磁性） |
| 01 | `scripts/01_multiferroic_screen.py` | `results/tables/master.csv` | `results/step01_multiferroic.csv` + master 更新 | `mf_*` 字段 |
| 02 | `scripts/02_rank_candidates.py` | `results/tables/master.csv` | `results/step02_rank.csv` + master 更新 | `rank_*` 字段 |
| 03 | `scripts/03_generate_runs.py` | master 或 CIF | `runs/{job_id}/stage*/` + `results/step03_prepare.csv` | POSCAR/INCAR/KPOINTS/POTCAR |
| 04 | `scripts/04_generate_pbs.py` | `runs/` + `config.yaml` | `results/pbs/run_all_progress.pbs` | PBS 脚本 |
| 06 | `scripts/06_collect_results.py` | `runs/` + master | `results/step06_collect.csv` + master 更新 | 状态字段 |
| 98 | `scripts/98_validate_pipeline.py` | master + `runs/` | 诊断日志 | 环境与结构检查 |

## 结果如何保存？

此项目的大多数脚本都会在运行时写出文件，你只需要通过 `--out` 或 `--out-csv` 指定路径即可保存结果，默认路径通常在 `results/` 目录下。下面是常见脚本的保存方式：

### 结构筛选结果

`scripts/screen_structures.py` 会把筛选结果保存为 CSV：

```bash
python -m scripts.screen_structures \
  --cif-dir data/cif \
  --out results/all_screen.csv
```

### 多铁性候选

`scripts/multiferroic_screen.py` 会基于 `--all-screen` 的输入生成候选列表：

```bash
python -m scripts.multiferroic_screen \
  --all-screen results/all_screen.csv \
  --out results/multiferroic.csv \
  --merge-all-screen
```

### 排序与批量生成

`scripts/rank_and_generate.py` 会输出排序结果 CSV，并在提供 `--workdir` 时写入计算目录：

```bash
python -m scripts.rank_and_generate \
  --csv results/multiferroic.csv \
  --top 30 \
  --out-csv results/ranked_candidates.csv \
  --cif-dir data/cif \
  --workdir work/vasp_runs \
  --potcar-dir /path/to/potpaw \
  --config config.yaml
```

### VASP 任务目录

`scripts.submit_vasp.py` 会根据 `--workdir` 写入 VASP 计算目录：

```bash
python -m scripts.submit_vasp \
  --cif-dir data/cif \
  --potcar-dir /path/to/potpaw \
  --config config.yaml \
  --workdir work/vasp_runs
```

如果你想自定义保存位置，请直接修改参数中的路径即可。

## 一键命令示例（可空跑）

以下示例在没有真实 VASP 输出时也能执行到生成 CSV（使用 `--dry-run`），请按编号顺序运行：

### 示例 1：从 CIF 到 master、筛选、多铁性标注

```bash
python -m scripts.00_screen_structures --cif-dir data/cif
python -m scripts.01_multiferroic_screen
python -m scripts.02_rank_candidates --top 30
```

### 示例 2：生成 runs 目录与 PBS（空跑）

```bash
python -m scripts.03_generate_runs \
  --potcar-dir /path/to/potpaw \
  --config config.yaml \
  --dry-run
python -m scripts.04_generate_pbs --config config.yaml
```

### 示例 3：收集结果与自检（无 VASP 输出也可运行）

```bash
python -m scripts.06_collect_results
python -m scripts.98_validate_pipeline --potcar-dir /path/to/potpaw
```
