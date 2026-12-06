# Golden Gate Bridge tower study

A [Harbor](https://harborframework.com/) task for 3D CAD agents. Given an editable suspension bridge and a reference image, the agent revises the bridge in place and submits one AutoCAD-compatible DXF. The task tests whether the agent can translate a visual reference into editable geometry and save views that show its work.

![The reference bridge and five model submissions viewed in AutoCAD](TASK/media/bridge-comparison.gif)

We opened the reference drawing and all five submissions in **Autodesk AutoCAD 2027**. The GIF starts with each drawing’s opening view, then shows the same tower, pier and full-span camera positions across all six drawings. We exported the viewports from AutoCAD and assembled them on a white background.

## What the agent builds

The two towers stand 1,280 meters apart. Each needs four open bays above the roadway and two stacked X-braced panels below it. The agent preserves the suspended roadway, models a continuous deck-edge truss, and sets the red-orange steelwork against water and headlands. It saves a low perspective along the span and an oblique overview of the full bridge.

The solver receives `/app/input/starter.dxf` and `/app/input/target.png`. It writes the finished drawing to `/app/output/bridge.dxf`. The Linux environment includes Python, ezdxf, NumPy and Pillow. [Full task instructions](TASK/instruction.md)

## Scoring

| Component | Points | What it measures |
|---|---:|---|
| CAD checks | 50 | Drawing units, deck and cable geometry, tower openings, lower bracing, water, headlands and saved views |
| Blind visual review | 50 | Tower design, pier and bracing, suspended span, site and materials, and composition |

The verifier renders the submitted DXF and gives Astra (`gpt-6.2-astra`) the reference and the candidate views. The five visual criteria are worth 0, 5 or 10 points each. The Harbor reward is the sum of both components divided by 100. [Geometry checks](TASK/tests/geometry.py) · [Visual scoring criteria](TASK/tests/rubric.json)

## Model results

![Combined drawing scores out of 100. Inkling 2 Small 80, Inkling 2 Mini 65, Qwen 3.8 27B 60, Kimi K3 50, and Inkling Small 25.](TASK/media/model-scores.png)

The bars show the combined score for each submitted drawing. The Pass@1 labels use a **70/100 cutoff** applied to the first attempt at this single task. The displayed Qwen and Kimi drawings used four times the original output budget.

## Run the task

Use Docker, Harbor, uv and a signed-in Codex CLI with access to the Astra judge. From the repository root, run the included reference solution with

```sh
./TASK/run-local.sh -a oracle
```

To evaluate a model, set `SOLVER_MODEL` to its provider/model ID and configure the solver provider’s credentials:

```sh
./TASK/run-local.sh -a terminus-2 -m "$SOLVER_MODEL"
```

The local runner collects the DXF and grades it on the host. It writes the combined results to `bridge-jobs/<job>/bridge-scores.json` and the per-drawing breakdown to `<trial>/astra/score.json`.

For a Harbor installation that supports separate verifier environments, set `ASTRA_API_KEY` for a Responses API endpoint serving the pinned judge and run `harbor run -p ./TASK -a oracle`. Set `ASTRA_BASE_URL` when using a custom endpoint. [Harbor verifier documentation](https://docs.harborframework.com/tasks/separate-verifier)
