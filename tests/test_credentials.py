"""Credential boundaries and actual uv dotenv behavior; no provider requests."""

import json
import os
import shutil
import subprocess
import sys

import pytest

from xai_vision import cli
from xai_vision.generative_adapters import (
    API_KEY_VARIABLES,
    AnthropicAdapter,
    ChatCompletionsAdapter,
)
from xai_vision.generative_contracts import GenerativeModel, MultimodalConfig, RequestPolicy

PROFILES = [
    ("anthropic", "claude-haiku-4-5-20251001"),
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
        (AnthropicAdapter if provider == "anthropic" else ChatCompletionsAdapter)(
            GenerativeModel(provider=provider, model=model), key
        )
    assert str(caught.value) == (
        f"Set {' or '.join(API_KEY_VARIABLES[provider])} to a non-placeholder API key "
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
    for names in API_KEY_VARIABLES.values():
        for name in names:
            monkeypatch.delenv(name, raising=False)
    with pytest.raises(SystemExit, match="1"):
        cli.main()
    assert API_KEY_VARIABLES[provider][0] in capsys.readouterr().err
    assert not output.exists()

    sentinel = "fixture-credential"
    monkeypatch.setenv(API_KEY_VARIABLES[provider][0], sentinel)

    def capture(model_arg, api_key):
        assert model_arg == config.model
        assert api_key == sentinel
        raise RuntimeError("client boundary reached")

    monkeypatch.setattr(
        "xai_vision.generative_adapters."
        + ("AnthropicAdapter" if provider == "anthropic" else "ChatCompletionsAdapter"),
        capture,
    )
    with pytest.raises(SystemExit, match="1"):
        cli.main()
    captured = capsys.readouterr()
    assert "client boundary reached" in captured.err
    assert sentinel not in captured.out + captured.err
    assert not output.exists()


@pytest.mark.parametrize(
    "preferred,fallback,expected",
    [
        ("project-fixture", "standard-fixture", "project-fixture"),
        ("project-fixture", None, "project-fixture"),
        (None, "standard-fixture", "standard-fixture"),
        (None, None, None),
        ("", "standard-fixture", None),
        (" ", "standard-fixture", None),
        ("replace-locally", "standard-fixture", None),
        ("bad\nfixture", "standard-fixture", None),
        ("caf\u00e9", "standard-fixture", None),
        (None, "bad fixture", None),
    ],
)
@pytest.mark.parametrize(
    "provider,model,project_name,standard_name",
    [
        ("gemini", "gemini-3.1-flash-lite", "XAI_GEMINI_API_KEY", "GEMINI_API_KEY"),
        ("groq", "qwen/qwen3.8-27b", "XAI_GROQ_API_KEY", "GROQ_API_KEY"),
    ],
)
def test_project_key_precedence_and_validation(
    tmp_path,
    monkeypatch,
    capsys,
    preferred,
    fallback,
    expected,
    provider,
    model,
    project_name,
    standard_name,
):
    config = MultimodalConfig(
        model=GenerativeModel(provider=provider, model=model),
        policy=RequestPolicy(allow_external=True, free_tier_confirmed=True),
    )
    path = tmp_path / "config.json"
    path.write_text(config.model_dump_json(), encoding="utf-8")
    output = tmp_path / "run"
    monkeypatch.setattr(
        sys, "argv", ["xai-vision", "multimodal", "--config", str(path), "--output", str(output)]
    )
    for name, value in ((project_name, preferred), (standard_name, fallback)):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)

    import openai

    captured_keys = []

    def capture_client(**kwargs):
        captured_keys.append(kwargs["api_key"])
        kwargs["http_client"].close()
        raise RuntimeError("client boundary reached")

    monkeypatch.setattr(openai, "OpenAI", capture_client)
    with pytest.raises(SystemExit, match="1"):
        cli.main()
    assert captured_keys == ([] if expected is None else [expected])
    captured = capsys.readouterr()
    if expected is None:
        assert f"{project_name} or {standard_name}" in captured.err
    else:
        assert "client boundary reached" in captured.err
    for value in (preferred, fallback):
        if value and value.strip():
            assert value not in captured.out + captured.err
    assert not output.exists()
    assert os.environ.get(project_name) == preferred
    assert os.environ.get(standard_name) == fallback


@pytest.mark.parametrize("inherited", [None, "process-fixture", ""])
@pytest.mark.parametrize("variable", ["XAI_GEMINI_API_KEY", "GEMINI_API_KEY"])
def test_uv_dotenv_precedence(tmp_path, inherited, variable):
    uv = shutil.which("uv")
    assert uv, "Run tests through the documented uv development environment"
    dotenv = tmp_path / ".env"
    dotenv.write_text(f"{variable}=file-fixture\n", encoding="utf-8")
    environment = {
        name: os.environ[name]
        for name in ("PATH", "SystemRoot", "TEMP", "TMP", "HOME", "USERPROFILE")
        if name in os.environ
    }
    if inherited is not None:
        environment[variable] = inherited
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
            f"import json, os; print(json.dumps(os.environ.get('{variable}')))",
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
