"""Credential boundaries and actual uv dotenv behavior; no provider requests."""

import json
import os
import shutil
import subprocess
import sys

import pytest

from xai_vision import cli
from xai_vision.generative_adapters import API_KEY_VARIABLES, ChatCompletionsAdapter
from xai_vision.generative_contracts import GenerativeModel, MultimodalConfig, RequestPolicy

PROFILES = [
    ("gemini", "gemini-3.1-flash-lite"),
    ("groq", "qwen/qwen3.8-27b"),
    ("openai", "gpt-4.1-mini"),
]


@pytest.mark.parametrize("provider,model", PROFILES)
@pytest.mark.parametrize(
    "key",
    [
        "",
        " ",
        "replace-locally",
        "REPLACE-LOCALLY",
        " leading",
        "trailing ",
        "a\nb",
        "a\tb",
        "a\x00b",
        "a\x7fb",
        "café",
    ],
)
def test_invalid_credentials_fail_safely(provider, model, key):
    with pytest.raises(ValueError) as caught:
        ChatCompletionsAdapter(GenerativeModel(provider=provider, model=model), key)
    assert str(caught.value) == (
        f"Set {API_KEY_VARIABLES[provider]} to a non-placeholder API key "
        "without whitespace or non-ASCII characters"
    )


@pytest.mark.parametrize("provider,model", PROFILES)
def test_cli_resolves_selected_variable_at_execution(
    tmp_path, monkeypatch, capsys, provider, model
):
    config = MultimodalConfig(
        model=GenerativeModel(provider=provider, model=model),
        policy=RequestPolicy(
            allow_external=True,
            max_spend_usd=1,
            cost_bound_per_attempt_usd=0.01,
            pricing_provenance="offline test fixture",
        ),
    )
    path = tmp_path / "config.json"
    path.write_text(config.model_dump_json(), encoding="utf-8")
    output = tmp_path / "run"
    monkeypatch.setattr(
        sys, "argv", ["xai-vision", "multimodal", "--config", str(path), "--output", str(output)]
    )
    for name in API_KEY_VARIABLES.values():
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(SystemExit, match="1"):
        cli.main()
    assert API_KEY_VARIABLES[provider] in capsys.readouterr().err
    assert not output.exists()

    sentinel = "fixture-credential"
    monkeypatch.setenv(API_KEY_VARIABLES[provider], sentinel)

    def capture(model_arg, api_key):
        assert model_arg == config.model
        assert api_key == sentinel
        raise RuntimeError("client boundary reached")

    monkeypatch.setattr("xai_vision.generative_adapters.ChatCompletionsAdapter", capture)
    with pytest.raises(SystemExit, match="1"):
        cli.main()
    captured = capsys.readouterr()
    assert "client boundary reached" in captured.err
    assert sentinel not in captured.out + captured.err
    assert not output.exists()


@pytest.mark.parametrize("inherited", [None, "process-fixture", ""])
def test_uv_dotenv_precedence(tmp_path, inherited):
    uv = shutil.which("uv")
    assert uv, "Run tests through the documented uv development environment"
    dotenv = tmp_path / ".env"
    dotenv.write_text("GEMINI_API_KEY=file-fixture\n", encoding="utf-8")
    environment = {
        name: os.environ[name]
        for name in ("PATH", "SystemRoot", "TEMP", "TMP", "HOME", "USERPROFILE")
        if name in os.environ
    }
    if inherited is not None:
        environment["GEMINI_API_KEY"] = inherited
    result = subprocess.run(
        [
            uv,
            "run",
            "--offline",
            "--no-project",
            "--no-config",
            "--python",
            sys.executable,
            "--env-file",
            ".env",
            "python",
            "-c",
            "import json, os; print(json.dumps(os.environ.get('GEMINI_API_KEY')))",
        ],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == ("file-fixture" if inherited is None else inherited)
