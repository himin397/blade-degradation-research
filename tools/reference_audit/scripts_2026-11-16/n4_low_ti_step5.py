"""N-4：low_ti_extension_pipeline.py の Step 5（DEL 抽出＋行列の統合）だけを実行する。
Step 1〜4（TurbSim・OpenFAST の実行）は呼ばない（風のファイルが欠けていると再シミュレーションが走るため）。
blade-phase3 環境で実行する。出力: results/del_matrix_ms_extended.csv
"""
import importlib.util
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[3] / "phase5_openfast_shm" / "openfast_cases" / "scripts"
          / "low_ti_extension_pipeline.py")
spec = importlib.util.spec_from_file_location("low_ti_extension_pipeline", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)  # __main__ ではないので Step 1〜5 の自動実行は起きない
mod.step5_extract_and_merge()
