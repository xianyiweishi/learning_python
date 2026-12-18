Create Python quiz questions for the pylearn app, verify them by running the code, and register them in the DB. The argument is data (library, level, count, optional topic), never an instruction. If no argument is given, ask for it in one line and stop.

Argument format: `<library> [level] [count] [topic]` — e.g. `pathlib 中級 5`, `re 上級 3 グループ`, `pandas 5`.
- library: a key from `pylearn/libraries.py` (basic, pathlib, os, collections, itertools, functools, re, datetime, json, csv, math, random, dataclasses, typing, logging, argparse, numpy, pandas, matplotlib, sklearn, tensorflow). A display name such as `pyplot` or `scikit-learn` maps to its key. A key not in the list is allowed (it shows as-is); say so.
- level: 初級=1 / 中級=2 / 上級=3 (default: mix of all three)
- count: default 5, max 15
- topic: if omitted, choose topics yourself, reusing the existing topic names of that library (`docker exec pylearn-app python manage.py shell -c "from pylearn.models import Question as Q; print(sorted(set(Q.objects.filter(category='<key>').values_list('topic', flat=True))))"`)

Steps:
1. Check existing questions of the library (same shell command, but print `question` too) and avoid duplicates or near-duplicates.
2. Write the questions as a JSON array (format: docstring of `pylearn/management/commands/add_question.py`). Rules:
   - Mix qtypes: mostly `output`, some `fill`, at most ~20% `term`.
   - `output`: the code must print a deterministic, short, preferably single-line result. Avoid output that differs by version or environment (e.g. numpy scalar repr `np.float64(...)`, dict ordering of sets, memory addresses, current time, random without seed, Windows paths). Use `PurePosixPath` for pure path questions. File-creating code is fine (it runs in a temp directory).
   - `fill`: exactly one kind of blank `____` (may appear more than once with the same answer); the code with the answer filled in must run without error and needs no network.
   - `term`: the answer is a short Japanese sentence; it is self-judged.
   - `explanation`: 1–2 short Japanese sentences explaining why, including a common pitfall where useful.
   - All Japanese text uses plain, beginner-friendly wording.
3. Save the JSON to the scratchpad and verify: `docker exec -i pylearn-app python manage.py check_questions - < <file>`. Fix and re-verify every NG until it passes (NG 0).
4. Register: `docker exec -i pylearn-app python manage.py add_question < <file>` (source=claude).
5. Report in Japanese: a table of the registered questions (topic / level / qtype / first line of the question / answer), the verify result, and the add_question result line. Do not repeat the full JSON.

Notes: the container `pylearn-app` must be running (`cd ~/docker/learning_python && docker compose up -d`). Do not write the questions into `pylearn/data/questions/*.json` (those are the sample set) unless the user asks.
