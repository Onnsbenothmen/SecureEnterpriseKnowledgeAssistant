from __future__ import annotations

import json
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from src.api import auth
from src.config import get_settings
from src.permissions.rbac import UserContext

router = APIRouter(prefix="/evaluation", tags=["evaluation"])

_lock = threading.Lock()
_running = False


def _results_files() -> tuple[Path, Path, Path]:
    settings = get_settings()
    return (
        settings.results_dir / "evaluation.json",
        settings.results_dir / "backend_benchmark.json",
        settings.results_dir / "evaluation_history.jsonl",
    )


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else None
    except (ValueError, OSError):
        return None


def _history(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return list(reversed(rows[-20:]))


def _execute(settings: Any) -> None:
    global _running
    try:
        from src.evaluation.run_eval import run_evaluation

        result = run_evaluation(settings)
        evaluation_path, _, history_path = _results_files()
        entry = {
            "created_at": datetime.now(UTC).isoformat(),
            "recall_at_10": result["retrieval"]["mock_reranker"]["recall_at_10"],
            "mrr_at_10": result["retrieval"]["mock_reranker"]["mrr_at_10"],
            "ndcg_at_10": result["retrieval"]["mock_reranker"]["ndcg_at_10"],
            "leakage_rate": result["security"]["leakage_rate"],
            "groundedness": result["generation"]["groundedness"],
        }
        history_path.parent.mkdir(parents=True, exist_ok=True)
        with history_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        if not evaluation_path.exists():
            raise RuntimeError("L'évaluation n'a pas produit de résultats")
    except Exception:
        pass
    finally:
        with _lock:
            _running = False


@router.get("")
def evaluation(user: UserContext = Depends(auth.current_user)) -> dict[str, Any]:
    evaluation_path, benchmark_path, history_path = _results_files()
    data = _load_json(evaluation_path)
    return {
        "available": data is not None,
        "message": "" if data else "Aucune évaluation enregistrée. Lancez une évaluation pour obtenir des métriques réelles.",
        "data": data,
        "benchmark": _load_json(benchmark_path),
        "history": _history(history_path),
        "running": _running,
    }


@router.post("/run", status_code=status.HTTP_202_ACCEPTED)
def run_evaluation_endpoint(
    background_tasks: BackgroundTasks,
    user: UserContext = Depends(auth.require_admin),
) -> dict[str, Any]:
    global _running
    settings = get_settings()
    if not (settings.eval_dir / "qa_dataset.jsonl").exists() or not (settings.eval_dir / "security_tests.jsonl").exists():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Jeux de données d'évaluation absents. Générez-les avant de lancer l'évaluation.",
        )
    with _lock:
        if _running:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Une évaluation est déjà en cours")
        _running = True
    background_tasks.add_task(_execute, settings)
    return {"message": "Évaluation lancée", "running": True}
