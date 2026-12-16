"""Read-only check whether a catalog tool is present on this machine.

The check uses a PATH lookup only (``shutil.which``). NEXUS never starts,
installs or configures a tool, and a missing name only means the executable was
not found in PATH, not that the tool is absent from the machine.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from typing import Callable

from nexus.catalog.models import Tool
from nexus.recommender.features import current_host_platform

# Tool id -> executable names to look for in PATH, in order.
TOOL_EXECUTABLES: dict[str, tuple[str, ...]] = {
    "nmap": ("nmap",),
    "rustscan": ("rustscan",),
    "whatweb": ("whatweb",),
    "amass": ("amass",),
    "theharvester": ("theHarvester", "theharvester"),
    "burp-suite": ("burpsuite",),
    "owasp-zap": ("zaproxy", "zap.sh", "zap"),
    "ffuf": ("ffuf",),
    "nikto": ("nikto",),
    "testssl.sh": ("testssl.sh", "testssl"),
    "wireshark": ("wireshark", "tshark"),
    "tcpdump": ("tcpdump",),
    "bloodhound": ("bloodhound", "bloodhound-python", "bloodhound-ce"),
    "pingcastle": ("PingCastle.exe",),
    "purple-knight": ("PurpleKnight.exe",),
    "netexec": ("netexec", "nxc", "crackmapexec"),
    "volatility3": ("vol", "vol.py", "volatility3"),
    "autopsy": ("autopsy",),
    "plaso": ("log2timeline.py", "psort.py"),
    "yara": ("yara", "yara64"),
    "greenbone-openvas": ("gvm-cli", "openvas", "openvas-start"),
}


@dataclass(frozen=True)
class InstallStatus:
    """Result of the local PATH check for one catalog tool."""

    state: str  # installed | missing | unsupported | unchecked
    detail: str

    @property
    def installed(self) -> bool:
        return self.state == "installed"

    @property
    def short_label(self) -> str:
        if self.state == "installed":
            return f"Installed: {self.detail}"
        if self.state == "missing":
            return "Not found in PATH"
        if self.state == "unsupported":
            return "Not listed for this machine"
        return "Install status not checked"

    @property
    def label(self) -> str:
        if self.state == "installed":
            return f"Executable found in PATH: {self.detail}"
        if self.state == "missing":
            return (
                "No executable found in PATH. The tool may still be installed "
                "in another location, in a container or in a virtual environment."
            )
        if self.state == "unsupported":
            return "The catalog does not list this tool for the operating system NEXUS runs on."
        return "No executable name is recorded for this tool, so NEXUS does not check it."


def check_tool(
    tool: Tool,
    which: Callable[[str], str | None] = shutil.which,
    host_platform: str | None = None,
) -> InstallStatus:
    """Look up one tool's executable names in PATH. Never runs the tool."""
    host = (host_platform or current_host_platform()).strip().lower()
    if not tool.supports(host):
        return InstallStatus("unsupported", host)
    names = TOOL_EXECUTABLES.get(tool.id)
    if not names:
        return InstallStatus("unchecked", "")
    for name in names:
        found = which(name)
        if found:
            return InstallStatus("installed", found)
    return InstallStatus("missing", ", ".join(names))
