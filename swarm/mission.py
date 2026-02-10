"""Mission parsing utilities"""

import os
from pathlib import Path
import yaml

from swarm.types import Mission


def parse_mission_from_file(filepath: str) -> Mission:
    """Parse mission.md into Mission object"""
    
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Mission file not found: {filepath}")
    
    with open(filepath, "r") as f:
        content = f.read()
    
    # Simple parsing - extract sections
    objective = extract_section(content, "Objective")
    background = extract_section(content, "Background")
    constraints_str = extract_section(content, "Constraints")
    kpis_str = extract_section(content, "Success Criteria")
    
    # Parse KPIs (simplified)
    kpis = parse_kpi_lines(kpis_str)
    constraints = [c.strip() for c in constraints_str.split("\n") if c.strip() and not c.startswith("-")]
    
    return Mission(
        objective=objective,
        kpis=kpis,
        constraints=constraints,
        background=background
    )


def extract_section(content: str, section_name: str) -> str:
    """Extract a section from markdown"""
    lines = content.split("\n")
    in_section = False
    result = []
    
    for line in lines:
        if f"## {section_name}" in line:
            in_section = True
            continue
        
        if in_section:
            if line.startswith("## "):
                break
            result.append(line)
    
    return "\n".join(result).strip()


def parse_kpi_lines(kpi_text: str) -> dict:
    """Parse KPI lines into dict"""
    kpis = {}
    
    for line in kpi_text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        
        # Simple parser: "Name: target"
        if ":" in line:
            parts = line.split(":")
            if len(parts) >= 2:
                name = parts[0].strip().lower().replace(" ", "_")
                value = parts[1].strip()
                
                # Try to parse as float
                try:
                    kpis[name] = float(value)
                except ValueError:
                    kpis[name] = value
    
    return kpis


def get_current_mission() -> Mission:
    """Load mission.md from current directory"""
    mission_file = Path("mission.md")
    
    if not mission_file.exists():
        raise FileNotFoundError(
            "mission.md not found. Please create one first. "
            "Use mission.template.md as a starting point."
        )
    
    return parse_mission_from_file("mission.md")
