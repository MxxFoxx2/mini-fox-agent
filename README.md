# Mini Fox Agent

An experimental, MIT-licensed fork of [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent), focused on reliability, efficient use of open-weight models, and minimal agent scaffolding.

**Status:** development preview. No independent benchmark improvement is claimed yet.

## Principles

- Keep the original Bash-only action interface and independent shell commands.
- Preserve the original linear trajectory and default model behavior.
- Keep the core small; prefer existing extension interfaces.
- Measure quality, cost, latency, and token usage before adopting behavior-changing optimizations.
- Keep research-oriented changes opt-in and reproducible.

## Try from source

```bash
git clone https://github.com/MxxFoxx2/mini-fox-agent.git
cd mini-fox-agent
python -m pip install -e .
fox --help
```

On Windows, install [Git for Windows](https://gitforwindows.org/) to provide Git Bash. The local execution environment uses Git Bash rather than cmd.exe. If automatic detection fails, set `MSWEA_BASH_PATH` to an absolute path such as `C:\Program Files\Git\bin\bash.exe`. Do not point it to the WSL launcher. The agent still executes each command independently. Windows process-tree cleanup on timeout is best-effort, not a security sandbox.

The Python import namespace and legacy CLI aliases are retained for compatibility. Install in a dedicated virtual environment rather than alongside upstream mini-swe-agent. Existing MSWEA_* configuration variables are supported; the default global config directory is separate from upstream.

The first development milestone preserves checkpoints using atomic file replacement. It does not yet implement session resumption or context compaction.

## Upstream

The initial baseline is upstream commit [04d809c](https://github.com/SWE-agent/mini-swe-agent/commit/04d809ceab9df28f9adaed044884180159172930), corresponding to the original 2.4.6 development lineage. Original documentation is available at [mini-swe-agent.com](https://mini-swe-agent.com/latest/). Original authorship and MIT license are retained.

## Attribution

If you found this work helpful, please consider citing the [SWE-agent paper](https://arxiv.org/abs/2405.15793) in your work:

```bibtex
@inproceedings{yang2024sweagent,
  title={{SWE}-agent: Agent-Computer Interfaces Enable Automated Software Engineering},
  author={John Yang and Carlos E Jimenez and Alexander Wettig and Kilian Lieret and Shunyu Yao and Karthik R Narasimhan and Ofir Press},
  booktitle={The Thirty-eighth Annual Conference on Neural Information Processing Systems},
  year={2024},
  url={https://arxiv.org/abs/2405.15793}
}
```

