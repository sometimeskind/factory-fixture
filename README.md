# factory-fixture

Test repo of the homelab agent factory ([sometimeskind/factory](https://github.com/sometimeskind/factory)):
scripted issues and a canary app. Nothing here is real. The issues are written by a test, for
agents to work on, and the app serves nobody.

## The canary

A small HTTP service, Python standard library only.

| Path | Answer |
|------|--------|
| `/healthz` | `200`, `{"status": "ok"}` |
| `/` | `200`, the app's name and the greeting in `CANARY_GREETING` |
| anything else | `404` |

- `deploy/app/canary.py` is the app, and `tests/` has its tests.
- `deploy/` is a kustomization for the namespace `factory-canary`. The app is mounted from a
  ConfigMap into the stock Python image, so there is no image to build: **a merge to `main` is
  the whole deploy**, and reverting it is the whole rollback.
- There is no Service: nothing calls the canary but the probes, and the cluster refuses one.
- The namespace, its network policy and its limits belong to the cluster's own repo, not to
  this one.

## Checks

```sh
python3 -m unittest discover -s tests -v
kubectl kustomize deploy
```

CI runs both as the job `Tests`, which a merge needs.
