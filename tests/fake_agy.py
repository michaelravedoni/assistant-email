#!/usr/bin/env python3
"""Faux binaire `agy` (Antigravity CLI) : mode headless -p / stream-json, enregistre ce qu'il reçoit.

En mode stream-json, il peut être lancé d'avance (processus de rechange) : il attend alors son message. Les réglages
de test (échec, attente, plantage) sont lus à la réception du message, dans l'environnement ou dans le fichier
FAKE_GEMINI_LOG + ".ctrl" (JSON), pour qu'un test puisse les changer après le lancement du processus.
"""
import json, os, sys, time
lance = time.time()
args = sys.argv[1:]
if args[:1] == ["models"]:
    print("Available models:\n  gemini-3-pro (default)\n  gemini-3-flash   fast\n- claude-sonnet-5")
    sys.exit(0)
reponse = ("<objet>Re: Devis site web</objet>\n<corps>\nBonjour Claire,\n\nLe délai de **6 semaines** est ferme "
           "dès réception de l'acompte.\n\nMeilleures salutations\n</corps>\n<modeles>devis.md</modeles>")
if "--input-format" in args:
    line = sys.stdin.readline()
    if not line:
        sys.exit(0)                 # entrée fermée sans message : processus de rechange arrêté
    prompt = json.loads(line)["message"]["content"]
    mode = "stream"
else:
    prompt = args[args.index("-p") + 1]
    mode = "json"
ctrl = {k: os.environ[k] for k in ("FAKE_GEMINI_FAIL", "FAKE_GEMINI_SLEEP", "FAKE_AGY_CRASH") if k in os.environ}
try:
    with open(os.environ["FAKE_GEMINI_LOG"] + ".ctrl", encoding="utf-8") as fh:
        ctrl.update(json.load(fh))
except (OSError, ValueError):
    pass
if mode == "stream" and ctrl.get("FAKE_AGY_CRASH"):
    sys.stderr.write("crash simulé\n")
    sys.exit(3)
with open(os.environ["FAKE_GEMINI_LOG"], "w", encoding="utf-8") as fh:
    json.dump({"argv": args, "prompt": prompt, "mode": mode, "cwd": os.getcwd(), "pid": os.getpid(),
               "attente": round(time.time() - lance, 2)}, fh)
time.sleep(float(ctrl.get("FAKE_GEMINI_SLEEP") or 0))
fail = ctrl.get("FAKE_GEMINI_FAIL")
env = {"conversation_id": "c1", "status": "ERROR" if fail else "SUCCESS", "response": "" if fail else reponse,
       "model": "gemini-3-flash", "duration_seconds": 1.2, "num_turns": 1, "usage": {"total_tokens": 10}}
if fail:
    env["error"] = "authentication required"
if mode == "json":
    print(json.dumps(env))
else:
    print(json.dumps({"event": "init", "conversation_id": "c1"}))
    print(json.dumps({"event": "step_update", "step": {"type": "thinking"}}))
    print(json.dumps({"event": "result", "result": env}), flush=True)
    if ctrl.get("FAKE_AGY_RESTE"):
        time.sleep(30)              # agy qui ne s'arrête pas tout seul après sa réponse
sys.exit(1 if fail else 0)
