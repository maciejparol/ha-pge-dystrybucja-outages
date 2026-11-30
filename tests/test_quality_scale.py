"""Keep the quality scale self-assessment complete and consistent."""

from pathlib import Path

from homeassistant.util.yaml import load_yaml_dict

FILE = (
    Path(__file__).parents[1]
    / "custom_components"
    / "pge_dystrybucja_outages"
    / "quality_scale.yaml"
)

# The rules of the Integration Quality Scale in Home Assistant 2026.11
# (script/hassfest/quality_scale.py).
RULES = {
    "bronze": [
        "action-setup", "appropriate-polling", "brands", "common-modules",
        "config-flow", "config-flow-test-coverage", "dependency-transparency",
        "docs-actions", "docs-conditions", "docs-high-level-description",
        "docs-installation-instructions", "docs-removal-instructions",
        "docs-triggers", "entity-event-setup", "entity-unique-id",
        "has-entity-name", "runtime-data", "test-before-configure",
        "test-before-setup", "unique-config-entry",
    ],
    "silver": [
        "action-exceptions", "config-entry-unloading",
        "docs-configuration-parameters", "docs-installation-parameters",
        "entity-unavailable", "integration-owner", "log-when-unavailable",
        "parallel-updates", "reauthentication-flow", "test-coverage",
    ],
    "gold": [
        "devices", "diagnostics", "discovery", "discovery-update-info",
        "docs-data-update", "docs-examples", "docs-known-limitations",
        "docs-supported-devices", "docs-supported-functions",
        "docs-troubleshooting", "docs-use-cases", "dynamic-devices",
        "entity-category", "entity-device-class", "entity-disabled-by-default",
        "entity-translations", "exception-translations", "icon-translations",
        "reconfiguration-flow", "repair-issues", "stale-devices",
    ],
    "platinum": ["async-dependency", "inject-websession", "strict-typing"],
}  # fmt: skip


def status_of(value: str | dict[str, str]) -> str:
    return value if isinstance(value, str) else value["status"]


def test_every_rule_is_assessed() -> None:
    rules = load_yaml_dict(str(FILE))["rules"]
    expected = {rule for tier in RULES.values() for rule in tier}
    assert set(rules) == expected


def test_exemptions_are_explained() -> None:
    rules = load_yaml_dict(str(FILE))["rules"]
    for name, value in rules.items():
        assert status_of(value) in {"done", "exempt", "todo"}, name
        if status_of(value) != "done":
            assert isinstance(value, dict), name
            assert value.get("comment"), name


def test_platinum() -> None:
    """Every rule up to Platinum is done or does not apply."""
    rules = load_yaml_dict(str(FILE))["rules"]
    assert all(status_of(value) != "todo" for value in rules.values())
