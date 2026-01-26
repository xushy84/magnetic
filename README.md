# Multiferroic-Pipeline (Optimized)

## 快速开始

1. 配置 `config.yaml` 中的 VASP、PBS 与筛选参数。
2. 结构筛选与候选生成：
   ```bash
   python -m scripts.screen_structures --cif-dir /path/to/cifs --out results/all_screen.csv
   python -m scripts.multiferroic_screen --cif-dir /path/to/cifs --out results/multiferroic.csv --merge-all-screen
   python -m scripts.rank_and_generate --csv results/all_screen_with_multiferroic.csv --top 30 --cif-dir /path/to/cifs --workdir work/vasp_runs --potcar-dir /path/to/POTCAR --config config.yaml
   ```
3. 生成运行脚本：
   ```bash
   python -m scripts.generate_run_all_pbs --config config.yaml --workdir work/vasp_runs
   ```
4. 结果收集与合并：
   ```bash
   python -m scripts.collect_results --workdir work/vasp_runs --out results/vasp_results.csv
   python -m scripts.merge_results --screen results/all_screen_with_multiferroic.csv --vasp results/vasp_results.csv
   ```
5. 根据阈值筛选并生成后续计算：
   ```bash
   python -m scripts.decide_and_generate --vasp-results results/vasp_results.csv --screen results/all_screen_with_multiferroic.csv --config config.yaml --cif-dir /path/to/cifs --potcar-dir /path/to/POTCAR --workdir work/vasp_runs
   ```

## 输出说明

- `results/vasp_results.csv`：从 `vasprun.xml`/`OUTCAR` 收集的 VASP 结果（能量、带隙、磁矩等）。
- `results/merged_results.csv`：结构筛选结果与 VASP 结果合并的明细表。
- `results/merged_summary.csv`：按 stage 优先级汇总的每个结构主结果。
- `results/decision.csv`：满足阈值的候选列表，用于生成后续计算。
