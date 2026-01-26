# Multiferroic-Pipeline (Optimized)

请先阅读 README 内的快速开始与配置说明。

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
