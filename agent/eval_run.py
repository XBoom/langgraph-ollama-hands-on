"""兼容：python -m agent.eval_run → app.cli.eval_run"""

from app.cli import eval_run as _mod

if __name__ == "__main__":
    results = _mod.run_eval(use_judge=False)
    print(f"{'case':<16}{'tool':<6}{'answer':<8}detail")
    for r in results:
        print(f"{r.case_id:<16}{str(r.tool_ok):<6}{str(r.answer_ok):<8}{r.detail}")
    passed = sum(r.passed for r in results)
    print(f"\n{passed}/{len(results)} passed")
