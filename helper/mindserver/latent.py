"""Random picture prompts from latentexplore (Random AI Prompt Local, H:\\latentexplore).

The path is its API's "Random toggle and Auto-fix" recipe (notes\\systems\\api.md):

    POST /api/prompt   {"template": "{#suggestion}" or "<theme>, {#suggestion}", "count": 1,
                        "settings": Krea provider context}          -> {"seed", "prompts": [text]}
    POST /api/rewrite  {"providerId": "ninfer", "prompt": text, "mode": "fix"}  -> {"text": fixed}

Auto-fix runs on the same NInfer (port 1234) that MindServer's chat uses.  Only the prompt comes
from latentexplore: MindServer draws it with its own ComfyUI job, like any other picture.
No automatic retries (api.md: generation must not be repeated behind the user's back).
"""

from __future__ import annotations

import httpx

# Matches the app's own output for the Krea2 workflow (api.md, "Matching the app's output").
SETTINGS = {
    "includeAdult": False,
    "mode": "Plain",
    "provider": "comfy-local",
    "providerParams": {"comfy-local": {"comfyWorkflow": "krea2"}},
    "autoAddFx": False,
    "autoAddArtists": False,
}
MAX_THEME = 200

# latentexplore's built-in Auto-fix instruction (targets/shared/_shared/rewriteSystem.js REWRITE_SYSTEM).
# Sent only with a theme, plus one sentence that keeps the theme the subject: the plain fix drops it
# when the random suggestion is busier (live test: "a lighthouse" became a portrait of a man).
FIX_SYSTEM = ("You are a prompt engineer for text-to-image models. Rewrite the user's raw, mechanical prompt into "
              "ONE clean, well-structured image-generation prompt that will produce a better result: fix grammar, "
              "remove redundancy and contradictions, group related ideas, and keep every important subject, style, "
              "and detail. Reply with ONLY the rewritten prompt \u2014 no preamble, no quotes, no explanation.")


def theme_text(theme: str) -> str:
    return " ".join(str(theme or "").replace("{", "").replace("}", "").split())[:MAX_THEME].strip(" ,")


class LatentError(RuntimeError):
    pass


def _err(r: httpx.Response) -> str:
    try:
        msg = r.json().get("error") or r.text
    except ValueError:
        msg = r.text
    return f"latentexplore answered {r.status_code}: {' '.join(str(msg).split())[:150]}"


def template(theme: str = "") -> str:
    theme = theme_text(theme)
    return f"{theme}, {{#suggestion}}" if theme else "{#suggestion}"


def random_prompt(url: str, theme: str = "", timeout: float = 180) -> tuple[str, str]:
    """(fixed prompt, raw random prompt).  Raises LatentError."""
    base = url.rstrip("/")
    try:
        r = httpx.post(base + "/api/prompt", timeout=30,
                       json={"template": template(theme), "count": 1, "settings": SETTINGS})
        if r.status_code != 200:
            raise LatentError(_err(r))
        prompts = r.json().get("prompts") or []
        raw = " ".join(str(prompts[0]).split()) if prompts else ""
        if not raw:
            raise LatentError("latentexplore returned no prompt")
        req = {"providerId": "ninfer", "prompt": raw, "mode": "fix"}
        if theme_text(theme):
            req["system"] = (f"{FIX_SYSTEM} The main subject of the picture must be {theme_text(theme)}: keep it "
                             "as the clear focus and fit the other ideas around it.")
        r = httpx.post(base + "/api/rewrite", timeout=timeout, json=req)
        if r.status_code != 200:
            raise LatentError(_err(r))
        fixed = " ".join(str(r.json().get("text", "")).split())
    except httpx.TimeoutException:
        raise LatentError("latentexplore did not answer in time") from None
    except httpx.HTTPError as e:
        raise LatentError(f"latentexplore is not reachable ({type(e).__name__})") from None
    except (ValueError, AttributeError, TypeError):
        raise LatentError("latentexplore sent an answer MindServer can't read") from None
    return fixed or raw, raw
