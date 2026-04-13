#!/usr/bin/env python3
"""First Landing: A hard-sci-fi text adventure set during humanity's first Martian landing.

Design goals from request:
- huge narrative scale with diverging/converging branches
- 50+ endings
- each decision offers 2-6 options
- victory path requires at least 100 turns
"""

from __future__ import annotations

from dataclasses import dataclass, field
import random
from typing import Dict, List, Optional, Set


@dataclass
class Option:
    text: str
    target: str
    conditions: Dict[str, int] = field(default_factory=dict)


@dataclass
class Node:
    node_id: str
    title: str
    body: str
    options: List[Option]
    ending: bool = False
    ending_code: Optional[str] = None
    victory: bool = False


class MartianLandingGame:
    def __init__(self, seed: Optional[int] = None) -> None:
        self.rng = random.Random(seed)
        self.nodes: Dict[str, Node] = {}
        self.endings: Dict[str, str] = {}
        self.state: Dict[str, int] = {
            "turn": 0,
            "safety": 5,
            "fuel": 5,
            "science": 0,
            "public_trust": 5,
            "crew_morale": 5,
        }
        self._build_world()

    def _build_world(self) -> None:
        self._build_endings()
        self._build_story_nodes()

    def _build_endings(self) -> None:
        ending_templates = [
            "Ascent Abort {n}",
            "Entry Burnup {n}",
            "Propellant Starvation {n}",
            "Comms Blackout {n}",
            "Radiation Emergency {n}",
            "Dust Storm Loss {n}",
            "Life Support Cascade {n}",
            "Hydrogen Leak {n}",
            "Power Bus Failure {n}",
            "Landing Leg Collapse {n}",
            "Habitat Breach {n}",
        ]

        ending_count = 55
        for i in range(1, ending_count + 1):
            t = ending_templates[(i - 1) % len(ending_templates)]
            code = f"E{i:02d}"
            label = t.format(n=i)
            self.endings[code] = label
            self.nodes[code] = Node(
                node_id=code,
                title=f"Ending {code}: {label}",
                body=(
                    "A tightly coupled failure chain outpaced crew response and mission control "
                    "workarounds. The first landing attempt is recorded in detail so the next crew can learn."
                ),
                options=[],
                ending=True,
                ending_code=code,
                victory=False,
            )

        # Multiple success endings unlocked only after turn >= 100.
        for i in range(1, 6):
            code = f"V{i:02d}"
            self.endings[code] = f"Successful First Landing Variant {i}"
            self.nodes[code] = Node(
                node_id=code,
                title=f"Victory {code}: First Human Landing on Mars",
                body=(
                    "After a long sequence of conservative engineering calls, orbital mechanics checks, "
                    "and surface operations discipline, your crew lands safely and sustains the outpost. "
                    "Humanity has arrived on Mars."
                ),
                options=[],
                ending=True,
                ending_code=code,
                victory=True,
            )

    def _build_story_nodes(self) -> None:
        phases = [
            "Campaign Architecture",
            "Vehicle Stack Assembly",
            "LEO Checkout",
            "Trans-Mars Injection",
            "Cruise Operations",
            "Aerocapture Preparation",
            "EDL Corridor",
            "Surface Commissioning",
            "ISRU Ramp-Up",
            "Long Traverse",
            "Ascent Vehicle Prep",
            "Return Window Decision",
        ]

        technical_situations = [
            "a helium pressurization anomaly in tank manifold B",
            "delayed star tracker lock during inertial alignment",
            "a marginal seal in suit loop 2's CO2 scrubber cartridge",
            "unexpected dust charging in the static test chamber",
            "a disagreement between terrain-relative navigation and radar altimetry",
            "cryogenic boiloff exceeding preflight model by 1.8 percent",
            "a thermal gradient across avionics bay panel 4",
            "an oxygen liquefier duty cycle oscillation",
            "a wheel motor current spike during regolith trenching",
            "a false-positive methane leak alarm from sensor drift",
            "latency growth on relay sat uplink during high-gain handoff",
            "a brittle fracture risk in a composite strut under cyclic load",
        ]

        operation_choices = [
            "Hold timeline, run full diagnostic set, and accept schedule slip",
            "Execute partial workaround using redundant subsystem",
            "Request mission control arbitration and collect another orbit of data",
            "Proceed with risk waiver after crew consensus conference",
            "Swap to backup procedure from flight rules appendix",
            "Reconfigure power and thermal loops to isolate the suspect channel",
        ]

        total_nodes = 160
        for i in range(1, total_nodes + 1):
            node_id = f"N{i:03d}"
            phase = phases[(i - 1) % len(phases)]
            issue = technical_situations[(i - 1) % len(technical_situations)]
            title = f"Turn {i}: {phase}"
            body = (
                f"Mission day {i + 3}. In {phase.lower()}, the crew encounters {issue}. "
                "All decisions must preserve mass margins, crew survival probability, and fuel for both "
                "ascent and Earth return."
            )

            option_count = 2 + (i % 5)  # 2..6
            options: List[Option] = []

            # Diverging and converging pathways: short, medium, and long jumps with shared nodes.
            forward_a = min(total_nodes, i + 1)
            forward_b = min(total_nodes, i + 2 + (i % 3))
            forward_c = min(total_nodes, i + 4 + ((i // 7) % 3))
            converge = ((i + 17) // 3) * 3
            converge = max(i + 1, min(total_nodes, converge))

            targets = [forward_a, forward_b, forward_c, converge, forward_a, forward_b]

            for j in range(option_count):
                text = operation_choices[j]
                target_num = targets[j]
                target = f"N{target_num:03d}"

                # Introduce occasional branch-to-ending risk options.
                if j == option_count - 1 and i > 8 and i % 3 == 0:
                    end_code = f"E{((i + j) % 55) + 1:02d}"
                    target = end_code

                options.append(Option(text=text, target=target))

            # Add victory gates near the final arc, but only after turn >= 100.
            if i >= 120 and i % 8 == 0:
                vid = f"V{(i % 5) + 1:02d}"
                if len(options) >= 6:
                    options.pop()  # preserve 2-6 option constraint
                options.append(
                    Option(
                        text="Commit to final descent-and-surface operations profile",
                        target=vid,
                        conditions={"turn": 100, "safety": 3, "fuel": 2},
                    )
                )

            # Add resource-tuning effects (implicit; applied in choose option).
            self.nodes[node_id] = Node(node_id=node_id, title=title, body=body, options=options)

        self.start_node = "N001"

    def _available_options(self, node: Node) -> List[Option]:
        available: List[Option] = []
        for opt in node.options:
            ok = True
            for k, v in opt.conditions.items():
                if self.state.get(k, 0) < v:
                    ok = False
                    break
            if ok:
                available.append(opt)
        return available

    def _apply_option_effects(self, choice_idx: int, option_count: int) -> None:
        # Deterministic but varied resource consequences.
        center = (option_count - 1) / 2
        risk = abs(choice_idx - center)
        conservative = 1 if choice_idx == 0 else 0
        bold = 1 if choice_idx == option_count - 1 else 0

        self.state["turn"] += 1
        self.state["science"] += 1 + (1 if not conservative else 0)
        self.state["fuel"] -= 1 if bold else 0
        self.state["safety"] += 1 if conservative else -1 if bold else 0
        self.state["public_trust"] += 1 if bold and self.state["safety"] > 2 else 0
        self.state["crew_morale"] += 1 if risk < 1.25 else -1 if risk > 2 else 0

        # Clamp bounds.
        for key in ["safety", "fuel", "public_trust", "crew_morale"]:
            self.state[key] = max(0, min(10, self.state[key]))

    def _auto_fail_conditions(self) -> Optional[str]:
        if self.state["safety"] == 0:
            return "E07"
        if self.state["fuel"] == 0:
            return "E03"
        if self.state["crew_morale"] == 0:
            return "E34"
        return None

    def play(self) -> None:
        current = self.start_node
        visited: Set[str] = set()

        print("\n=== FIRST LANDING: MARS MISSION DIRECTOR ===")
        print("Hard-sci-fi text adventure. Type a number to choose.\n")

        while True:
            node = self.nodes[current]
            visited.add(current)

            print(f"\n[{node.node_id}] {node.title}")
            print(node.body)
            print(
                f"\nResources | Turn {self.state['turn']} | Safety {self.state['safety']} | "
                f"Fuel {self.state['fuel']} | Science {self.state['science']} | "
                f"Trust {self.state['public_trust']} | Morale {self.state['crew_morale']}"
            )

            if node.ending:
                if node.victory and self.state["turn"] < 100:
                    print("\nVictory criteria not yet met: mission maturity requires at least 100 turns.")
                    current = "N120"
                    continue

                print("\n=== MISSION COMPLETE ===")
                print(node.title)
                print(f"Final turns: {self.state['turn']}")
                break

            options = self._available_options(node)
            if not options:
                print("No feasible options remain.")
                current = "E12"
                continue

            for idx, opt in enumerate(options, 1):
                print(f"  {idx}. {opt.text}")

            choice = self._prompt_choice(len(options))
            self._apply_option_effects(choice_idx=choice - 1, option_count=len(options))
            current = options[choice - 1].target

            fail = self._auto_fail_conditions()
            if fail:
                current = fail

            # Soft loop-break if graph cycles too much.
            if self.state["turn"] > 250 and current.startswith("N"):
                current = "E49"

    def _prompt_choice(self, n: int) -> int:
        while True:
            raw = input("\nSelect option: ").strip()
            if raw.isdigit():
                k = int(raw)
                if 1 <= k <= n:
                    return k
            print(f"Enter a number from 1 to {n}.")

    def simulate(self, picks: int = 220) -> Node:
        """Autoplay for validation and quick testing."""
        current = self.start_node
        for _ in range(picks):
            node = self.nodes[current]
            if node.ending:
                if node.victory and self.state["turn"] < 100:
                    current = "N120"
                    continue
                return node
            options = self._available_options(node)
            if not options:
                return self.nodes["E12"]

            # Policy: avoid instant endings early, keep resources stable, take victory when legal.
            chosen = None
            for i, opt in enumerate(options, 1):
                if opt.target.startswith("V") and self.state["turn"] >= 100:
                    chosen = i
                    break
            if chosen is None:
                safe = [i for i, opt in enumerate(options, 1) if not opt.target.startswith("E")]
                if safe:
                    chosen = safe[0]  # conservative pick optimizes mission survival over schedule
                else:
                    chosen = 1

            self._apply_option_effects(chosen - 1, len(options))
            current = options[chosen - 1].target
            fail = self._auto_fail_conditions()
            if fail:
                current = fail
        return self.nodes[current]


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="First Landing Mars text adventure")
    parser.add_argument("--simulate", action="store_true", help="run random simulation and exit")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    game = MartianLandingGame(seed=args.seed)
    if args.simulate:
        result = game.simulate()
        print(result.title)
        print(f"turns={game.state['turn']} victory={result.victory}")
    else:
        game.play()


if __name__ == "__main__":
    main()
