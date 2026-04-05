from __future__ import annotations

import random
import sys
from dataclasses import dataclass

import pygame
import pymunk


WINDOW_W = 1280
WINDOW_H = 720
HEADER_H = 84
FPS = 120
PHYSICS_DT = 1 / FPS

BOARD_RECT = pygame.Rect(70, 112, 1140, 578)
PLAY_RECT = pygame.Rect(124, 146, 1032, 510)
DESIGN_FINISH_Y = 153
DESIGN_LANE_XS = [285, 495, 705, 915]
DESIGN_LAUNCH_Y = PLAY_RECT.bottom - 70

BG = (243, 239, 232)
PLY = (238, 230, 212)
PLY_DARK = (198, 179, 150)
CUT = (215, 202, 179)
CUT_EDGE = (181, 160, 128)
HEADER_BG = (250, 248, 244)
HEADER_STROKE = (224, 219, 210)
TEXT = (54, 48, 41)
TEXT_MUTED = (110, 101, 89)
GREEN = (92, 174, 111)
GREEN_SOFT = (204, 229, 205)
BLUE = (89, 134, 215)
PANEL_BG = (246, 242, 235)
BUTTON_BG = (235, 231, 223)
BUTTON_ACTIVE = (215, 206, 190)
BUTTON_STROKE = (205, 195, 180)
RAIL = (123, 98, 74)
RAIL_SHADOW = (148, 124, 98)
PEG = (189, 96, 85)
BUMPER = (233, 184, 84)
TRIANGLE = (165, 144, 115)

MARBLE_COLORS = {
    "Blue": (78, 117, 205),
    "Red": (203, 85, 78),
    "Green": (74, 158, 115),
    "Gold": (223, 169, 59),
}

PRESET_OPTIONS = ["Balanced", "Bouncy", "Chaos"]
SPEED_OPTIONS = ["Slow", "Medium", "Fast"]
CHAOS_OPTIONS = ["Low", "Medium", "High"]
SPEED_IMPULSES = {"Slow": 1700.0, "Medium": 2300.0, "Fast": 2900.0}
SPACE_DAMPING = {"Slow": 0.998, "Medium": 0.9985, "Fast": 0.999}
CHAOS_CONFIG = {
    "Low": {"extra_pegs": 0, "extra_bumpers": 0, "bumper_elasticity": 1.08},
    "Medium": {"extra_pegs": 3, "extra_bumpers": 1, "bumper_elasticity": 1.16},
    "High": {"extra_pegs": 6, "extra_bumpers": 2, "bumper_elasticity": 1.24},
}

DESIGN_CHECKPOINT_YS = [PLAY_RECT.bottom - 80, 505, 430, 355, 280, 215, DESIGN_FINISH_Y]
STALL_SPEED = 24.0
STALL_SECONDS = 1.5
RACE_TIMEOUT = 45.0

COLLISION_MARBLE = 1


@dataclass
class Marble:
    name: str
    color: tuple[int, int, int]
    lane_index: int
    body: pymunk.Body
    shape: pymunk.Shape
    finished: bool = False
    removed: bool = False
    finish_rank: int | None = None
    finish_time: float | None = None
    stall_time: float = 0.0


@dataclass
class Button:
    rect: pygame.Rect
    label: str
    group: str
    value: str

    def draw(self, surface: pygame.Surface, font: pygame.font.Font, active: bool) -> None:
        fill = BUTTON_ACTIVE if active else BUTTON_BG
        pygame.draw.rect(surface, fill, self.rect, border_radius=14)
        pygame.draw.rect(surface, BUTTON_STROKE, self.rect, width=1, border_radius=14)
        text = font.render(self.label, True, TEXT)
        text_rect = text.get_rect(center=self.rect.center)
        surface.blit(text, text_rect)


class Game:
    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        pygame.display.set_caption("Tabletop Pinball V0")
        self.clock = pygame.time.Clock()
        self.font_small = pygame.font.SysFont("Avenir Next", 16)
        self.font_body = pygame.font.SysFont("Avenir Next", 20)
        self.font_title = pygame.font.SysFont("Avenir Next", 26, bold=True)

        self.speed = "Medium"
        self.chaos = "Medium"
        self.preset = "Balanced"
        self.density = 14
        self.seed_counter = 0
        self.seed = 0
        self.randomizer = random.Random()
        self.debug = False

        self.space: pymunk.Space | None = None
        self.static_shapes: list[pymunk.Shape] = []
        self.rails: list[tuple[tuple[float, float], tuple[float, float], int]] = []
        self.pegs: list[tuple[float, float, int]] = []
        self.bumpers: list[tuple[float, float, int]] = []
        self.triangles: list[tuple[tuple[int, int], tuple[int, int], tuple[int, int]]] = []
        self.marbles: list[Marble] = []
        self.finish_order: list[str] = []
        self.race_state = "ready"
        self.elapsed = 0.0
        self.winner: str | None = None
        self.jiggle_used = False
        self.buttons = self._build_buttons()

        self.reset_world(generate_new_seed=True)

    def _build_buttons(self) -> list[Button]:
        buttons: list[Button] = []
        y = 684
        buttons.append(Button(pygame.Rect(86, y, 88, 32), "Start", "action", "start"))
        buttons.append(Button(pygame.Rect(182, y, 88, 32), "Reset", "action", "reset"))

        y = 686
        for idx, label in enumerate(PRESET_OPTIONS):
            buttons.append(Button(pygame.Rect(344 + idx * 82, y, 74, 28), label, "preset", label))

        buttons.append(Button(pygame.Rect(652, 686, 28, 28), "-", "density", "down"))
        buttons.append(Button(pygame.Rect(728, 686, 28, 28), "+", "density", "up"))

        for idx, label in enumerate(SPEED_OPTIONS):
            buttons.append(Button(pygame.Rect(826 + idx * 66, y, 58, 28), label, "speed", label))

        for idx, label in enumerate(CHAOS_OPTIONS):
            buttons.append(Button(pygame.Rect(1074 + idx * 46, y, 40, 28), label, "chaos", label))

        return buttons

    def _to_world(self, x: float, y: float) -> tuple[float, float]:
        nx = (x - PLAY_RECT.left) / PLAY_RECT.width
        ny = (y - PLAY_RECT.top) / PLAY_RECT.height
        world_x = PLAY_RECT.left + (1.0 - ny) * PLAY_RECT.width
        world_y = PLAY_RECT.top + nx * PLAY_RECT.height
        return world_x, world_y

    def _to_design(self, x: float, y: float) -> tuple[float, float]:
        nx = (x - PLAY_RECT.left) / PLAY_RECT.width
        ny = (y - PLAY_RECT.top) / PLAY_RECT.height
        design_x = PLAY_RECT.left + ny * PLAY_RECT.width
        design_y = PLAY_RECT.top + (1.0 - nx) * PLAY_RECT.height
        return design_x, design_y

    def _rect_to_world(self, rect: pygame.Rect) -> pygame.Rect:
        p1 = self._to_world(rect.left, rect.top)
        p2 = self._to_world(rect.right, rect.bottom)
        left = min(p1[0], p2[0])
        top = min(p1[1], p2[1])
        width = abs(p2[0] - p1[0])
        height = abs(p2[1] - p1[1])
        return pygame.Rect(int(left), int(top), int(width), int(height))

    def reset_world(self, generate_new_seed: bool) -> None:
        if generate_new_seed:
            self.seed_counter += 1
        self.seed = 1000 + self.seed_counter
        self.randomizer = random.Random(self.seed)

        self.space = pymunk.Space()
        self.space.gravity = (0.0, 0.0)
        self.space.damping = SPACE_DAMPING[self.speed]
        self.space.iterations = 30

        self.static_shapes = []
        self.rails = []
        self.pegs = []
        self.bumpers = []
        self.triangles = []
        self.marbles = []
        self.finish_order = []
        self.race_state = "ready"
        self.elapsed = 0.0
        self.winner = None
        self.jiggle_used = False

        self._build_boundaries()
        if self.preset == "Balanced":
            self._build_balanced_preset()
        elif self.preset == "Bouncy":
            self._build_bouncy_preset()
        else:
            self._build_chaos_garden_preset()
        self._spawn_marbles()

    def _count_for_density(self, max_count: int, weight: float, minimum_if_nonzero: int = 0) -> int:
        if self.density <= 0:
            return 0
        count = round(self.density * weight)
        if count == 0 and minimum_if_nonzero > 0:
            count = minimum_if_nonzero
        return max(0, min(max_count, count))

    def _add_segment(
        self,
        a: tuple[float, float],
        b: tuple[float, float],
        radius: float,
        elasticity: float,
        friction: float,
        sensor: bool = False,
    ) -> None:
        assert self.space is not None
        world_a = self._to_world(*a)
        world_b = self._to_world(*b)
        shape = pymunk.Segment(self.space.static_body, world_a, world_b, radius)
        shape.elasticity = elasticity
        shape.friction = friction
        shape.sensor = sensor
        self.space.add(shape)
        self.static_shapes.append(shape)

    def _add_circle(
        self,
        center: tuple[float, float],
        radius: float,
        elasticity: float,
        friction: float,
    ) -> None:
        assert self.space is not None
        body = self.space.static_body
        world_center = self._to_world(*center)
        shape = pymunk.Circle(body, radius, world_center)
        shape.elasticity = elasticity
        shape.friction = friction
        self.space.add(shape)
        self.static_shapes.append(shape)

    def _add_triangle(self, points: list[tuple[float, float]], elasticity: float, friction: float) -> None:
        assert self.space is not None
        world_points = [self._to_world(x, y) for x, y in points]
        shape = pymunk.Poly(self.space.static_body, world_points)
        shape.elasticity = elasticity
        shape.friction = friction
        self.space.add(shape)
        self.static_shapes.append(shape)

    def _build_boundaries(self) -> None:
        left = PLAY_RECT.left + 30
        right = PLAY_RECT.right - 30
        top = PLAY_RECT.top + 8
        bottom = PLAY_RECT.bottom - 20
        wall_pts = [
            ((left, top), (left - 10, 250)),
            ((left - 10, 250), (left + 10, 360)),
            ((left + 10, 360), (left - 10, 490)),
            ((left - 10, 490), (left + 16, bottom)),
            ((right, top), (right + 10, 250)),
            ((right + 10, 250), (right - 8, 360)),
            ((right - 8, 360), (right + 10, 490)),
            ((right + 10, 490), (right - 16, bottom)),
            ((left + 36, bottom + 8), (right - 36, bottom + 8)),
        ]
        for a, b in wall_pts:
            self._add_segment(a, b, 1.5, 0.94, 0.52)

    def _build_balanced_preset(self) -> None:
        if self.density <= 0:
            return
        chaos_cfg = CHAOS_CONFIG[self.chaos]

        lower_fins = [
            (304, 506, -54, -34),
            (394, 470, -54, -16),
            (514, 506, -54, -34),
            (604, 470, -54, -16),
            (724, 506, -54, -34),
            (814, 470, -54, -16),
            (934, 506, -54, -34),
            (1024, 470, -54, -16),
        ]
        mid_fins = [
            (354, 410, -72, -38),
            (558, 404, -72, -38),
            (762, 410, -72, -38),
            (834, 354, -46, -40),
        ]
        upper_fins = [
            (304, 314, -48, -36),
            (496, 300, -46, -34),
            (696, 302, -46, -34),
            (916, 314, -48, -36),
        ]
        fins = lower_fins + mid_fins + upper_fins
        for fin in fins[: self._count_for_density(len(fins), 0.48)]:
            self._add_fin(*fin)

        pegs = [
            (286, 432, 13),
            (370, 392, 13),
            (486, 436, 13),
            (570, 390, 13),
            (686, 432, 13),
            (770, 392, 13),
            (914, 352, 13),
            (232, 452, 12),
            (586, 454, 12),
            (936, 444, 12),
            (326, 352, 12),
            (726, 346, 12),
            (828, 286, 12),
        ]
        bumpers = [
            (438, 424, 22),
            (648, 422, 22),
            (854, 424, 22),
            (332, 374, 20),
            (748, 374, 20),
        ]
        wedges = [(340, 236, 18), (540, 236, 18), (740, 236, 18)]

        peg_count = self._count_for_density(len(pegs), 0.32)
        bumper_count = self._count_for_density(len(bumpers), 0.14)
        wedge_count = self._count_for_density(len(wedges), 0.06)

        for x, y, r in pegs[:peg_count]:
            self._add_peg(x, y, r)

        for x, y, r in bumpers[: min(len(bumpers), bumper_count + chaos_cfg["extra_bumpers"])]:
            self._add_bumper(x, y, r, chaos_cfg["bumper_elasticity"])

        for cx, cy, size in wedges[:wedge_count]:
            self._add_wedge(cx, cy, size)

    def _build_bouncy_preset(self) -> None:
        if self.density <= 0:
            return
        chaos_cfg = CHAOS_CONFIG[self.chaos]

        fins = [
            (320, 522, -70, -24), (400, 482, -64, -18), (520, 522, -70, -24), (600, 482, -64, -18),
            (720, 522, -70, -24), (800, 482, -64, -18), (920, 522, -70, -24), (1000, 482, -64, -18),
            (364, 408, -78, -32), (474, 374, -72, -28), (594, 408, -78, -32), (704, 374, -72, -28),
            (824, 408, -78, -32), (934, 374, -72, -28),
            (320, 284, -58, -46), (486, 258, -56, -42), (650, 284, -58, -46), (816, 258, -56, -42), (980, 284, -58, -46),
        ]
        pegs = [
            (392, 432, 12), (642, 418, 12), (892, 432, 12), (480, 316, 12), (816, 316, 12),
        ]
        bumpers = [
            (324, 408, 22), (572, 388, 22), (822, 408, 22),
        ]

        for fin in fins[: self._count_for_density(len(fins), 0.62)]:
            self._add_fin(*fin)
        for x, y, r in pegs[: self._count_for_density(len(pegs), 0.14)]:
            self._add_peg(x, y, r)
        for x, y, r in bumpers[: min(len(bumpers), self._count_for_density(len(bumpers), 0.10) + max(0, chaos_cfg["extra_bumpers"] - 1))]:
            self._add_bumper(x, y, r, chaos_cfg["bumper_elasticity"] + 0.02)

    def _build_chaos_garden_preset(self) -> None:
        if self.density <= 0:
            return
        chaos_cfg = CHAOS_CONFIG[self.chaos]

        lower_fins = [
            (304, 506, -52, -30),
            (386, 472, -44, -14),
            (514, 506, -52, -30),
            (596, 472, -44, -14),
            (724, 506, -52, -30),
            (806, 472, -44, -14),
            (934, 506, -52, -30),
            (1016, 472, -44, -14),
        ]
        crown_fins = [
            (302, 248, -40, -26),
            (454, 238, -36, -22),
            (614, 246, -40, -26),
            (766, 238, -36, -22),
            (926, 248, -40, -26),
            (992, 248, -40, -26),
        ]
        fins = lower_fins + crown_fins
        for fin in fins[: self._count_for_density(len(fins), 0.22)]:
            self._add_fin(*fin, width=7)

        pegs = [
            (276, 434, 13), (420, 432, 13), (564, 434, 13), (708, 432, 13), (852, 434, 13), (996, 432, 13),
            (348, 386, 13), (492, 386, 13), (636, 386, 13), (780, 386, 13), (924, 386, 13),
            (276, 338, 13), (420, 338, 13), (564, 338, 13), (708, 338, 13), (852, 338, 13), (996, 338, 13),
            (348, 290, 13), (492, 290, 13), (636, 290, 13), (780, 290, 13), (924, 290, 13),
            (206, 390, 12), (1066, 390, 12), (348, 246, 12), (924, 246, 12), (564, 246, 12), (708, 246, 12),
        ]
        bumpers = [
            (348, 434, 22), (636, 434, 22), (924, 434, 22),
            (420, 386, 22), (708, 386, 22),
            (492, 338, 22), (780, 338, 22),
            (636, 290, 22),
            (276, 290, 20), (996, 290, 20),
        ]

        for x, y, r in pegs[: self._count_for_density(len(pegs), 0.46)]:
            self._add_peg(x, y, r)

        for x, y, r in bumpers[: min(len(bumpers), self._count_for_density(len(bumpers), 0.24) + chaos_cfg["extra_bumpers"])]:
            self._add_bumper(x, y, r, chaos_cfg["bumper_elasticity"] + 0.04)

    def _add_fin(self, x: float, y: float, dx: float, dy: float, width: int = 8) -> None:
        a = (x, y)
        b = (x + dx, y + dy)
        self.rails.append((self._to_world(*a), self._to_world(*b), width))
        self._add_segment(a, b, 4.0, 0.95, 0.48)

    def _add_peg(self, x: float, y: float, radius: int) -> None:
        self.pegs.append((*self._to_world(x, y), radius))
        self._add_circle((x, y), radius, elasticity=0.95, friction=0.4)

    def _add_bumper(self, x: float, y: float, radius: int, elasticity: float) -> None:
        self.bumpers.append((*self._to_world(x, y), radius))
        self._add_circle((x, y), radius, elasticity=elasticity, friction=0.36)

    def _add_wedge(self, cx: int, cy: int, size: int) -> None:
        points = [(cx - size, cy + size // 2), (cx, cy - size), (cx + size, cy + size // 2)]
        self.triangles.append(tuple((int(x), int(y)) for x, y in [self._to_world(px, py) for px, py in points]))
        self._add_triangle(points, elasticity=0.94, friction=0.42)

    def _spawn_marbles(self) -> None:
        assert self.space is not None

        self.marbles = []
        names = list(MARBLE_COLORS.keys())
        for lane_index, (name, color) in enumerate(MARBLE_COLORS.items()):
            body = pymunk.Body(mass=1.0, moment=pymunk.moment_for_circle(1.0, 0, 12))
            body.position = self._to_world(DESIGN_LANE_XS[lane_index], DESIGN_LAUNCH_Y)
            shape = pymunk.Circle(body, 12)
            shape.elasticity = 0.94
            shape.friction = 0.55
            shape.collision_type = COLLISION_MARBLE
            self.space.add(body, shape)
            self.marbles.append(
                Marble(
                    name=names[lane_index],
                    color=color,
                    lane_index=lane_index,
                    body=body,
                    shape=shape,
                )
            )

    def start_race(self) -> None:
        if self.race_state == "running":
            return
        if not self.marbles:
            self.reset_world(generate_new_seed=False)

        self.race_state = "running"
        impulse = SPEED_IMPULSES[self.speed]
        for marble in self.marbles:
            lane_variation = self.randomizer.uniform(-18.0, 18.0)
            side_bias = (marble.lane_index - 1.5) * 14.0
            marble.body.velocity = (0.0, 0.0)
            marble.body.angular_velocity = 0.0
            marble.body.apply_impulse_at_local_point((impulse, lane_variation + side_bias))

    def finish_marble(self, marble: Marble) -> None:
        if marble.finished:
            return
        assert self.space is not None

        marble.finished = True
        marble.finish_rank = len(self.finish_order) + 1
        marble.finish_time = self.elapsed
        self.finish_order.append(marble.name)
        self.winner = self.finish_order[0]
        self.space.remove(marble.shape, marble.body)

    def _finalize_last_active_if_needed(self) -> None:
        active = [m for m in self.marbles if not m.finished]
        if len(active) == 1 and len(self.finish_order) == len(self.marbles) - 1:
            self.finish_marble(active[0])

    def _remove_remaining_marbles(self) -> None:
        assert self.space is not None
        for marble in self.marbles:
            if marble.finished:
                continue
            self.space.remove(marble.shape, marble.body)
            marble.finished = True
            marble.removed = True

    def _handle_stalls(self, dt: float) -> None:
        active = [m for m in self.marbles if not m.finished]
        if not active:
            self.race_state = "finished"
            return

        for marble in active:
            speed = marble.body.velocity.length
            if speed < STALL_SPEED:
                marble.stall_time += dt
            else:
                marble.stall_time = 0.0

        finished_count = len(self.finish_order)
        if finished_count >= len(self.marbles) - 1:
            self._finalize_last_active_if_needed()
            return

        if finished_count >= len(self.marbles) - 2 and not self.jiggle_used:
            stuck = [m for m in active if m.stall_time >= STALL_SECONDS]
            if len(stuck) >= 2:
                self.jiggle_used = True
                for marble in stuck:
                    jiggle_x = self.randomizer.uniform(-85.0, 85.0)
                    jiggle_y = self.randomizer.uniform(-130.0, -50.0)
                    marble.body.apply_impulse_at_local_point((jiggle_x, jiggle_y))
                    marble.stall_time = 0.0

    def _progress_score(self, marble: Marble) -> float:
        if marble.finished:
            if marble.finish_rank is not None:
                return 1000.0 - marble.finish_rank
            return -1000.0

        _, y = self._to_design(marble.body.position.x, marble.body.position.y)
        crossed = 0
        for checkpoint_y in DESIGN_CHECKPOINT_YS:
            if y <= checkpoint_y:
                crossed += 1
        if crossed >= len(DESIGN_CHECKPOINT_YS):
            return float(len(DESIGN_CHECKPOINT_YS))

        previous_y = DESIGN_CHECKPOINT_YS[crossed - 1] if crossed > 0 else PLAY_RECT.bottom
        next_y = DESIGN_CHECKPOINT_YS[crossed]
        span = max(1.0, previous_y - next_y)
        local_progress = (previous_y - y) / span
        return crossed + max(0.0, min(0.999, local_progress))

    def current_leader(self) -> str | None:
        contenders = [m for m in self.marbles if not m.removed]
        if not contenders:
            return None
        leader = max(contenders, key=self._progress_score)
        return leader.name

    def update(self, dt: float) -> None:
        if self.race_state != "running" or self.space is None:
            return

        self.elapsed += dt
        self.space.step(PHYSICS_DT)

        for marble in self.marbles:
            if marble.finished:
                continue
            _, design_y = self._to_design(marble.body.position.x, marble.body.position.y)
            if design_y <= DESIGN_FINISH_Y:
                self.finish_marble(marble)

        self._handle_stalls(dt)
        if self.elapsed >= RACE_TIMEOUT and len(self.finish_order) < len(self.marbles):
            self._remove_remaining_marbles()
        if len(self.finish_order) == len(self.marbles):
            self.race_state = "finished"
        elif self.elapsed >= RACE_TIMEOUT:
            self.race_state = "finished"

    def handle_click(self, pos: tuple[int, int]) -> None:
        for button in self.buttons:
            if button.rect.collidepoint(pos):
                if button.group == "action":
                    if button.value == "start":
                        self.start_race()
                    else:
                        self.reset_world(generate_new_seed=True)
                elif button.group == "speed" and self.race_state != "running":
                    self.speed = button.value
                    self.reset_world(generate_new_seed=False)
                elif button.group == "chaos" and self.race_state != "running":
                    self.chaos = button.value
                    self.reset_world(generate_new_seed=False)
                elif button.group == "preset" and self.race_state != "running":
                    self.preset = button.value
                    self.reset_world(generate_new_seed=False)
                elif button.group == "density" and self.race_state != "running":
                    if button.value == "down":
                        self.density = max(0, self.density - 1)
                    else:
                        self.density = min(30, self.density + 1)
                    self.reset_world(generate_new_seed=False)
                break

    def draw(self) -> None:
        self.screen.fill(BG)
        self._draw_header()
        self._draw_board()
        if self.debug:
            self._draw_debug()
        pygame.display.flip()

    def _draw_header(self) -> None:
        header_rect = pygame.Rect(126, 18, 1028, 78)
        pygame.draw.rect(self.screen, HEADER_BG, header_rect, border_radius=26)
        pygame.draw.rect(self.screen, HEADER_STROKE, header_rect, width=1, border_radius=26)

        winner = self.winner or "None"
        winner_card = pygame.Rect(156, 30, 280, 54)
        pygame.draw.rect(self.screen, PANEL_BG, winner_card, border_radius=18)
        pygame.draw.rect(self.screen, HEADER_STROKE, winner_card, width=1, border_radius=18)

        winner_label = self.font_small.render("Winner", True, TEXT_MUTED)
        winner_value = self.font_title.render(winner, True, TEXT)

        self.screen.blit(winner_label, (176, 38))
        self.screen.blit(winner_value, (176, 54))

        preset_text = self.font_small.render(self.preset, True, TEXT_MUTED)
        self.screen.blit(preset_text, (760, 50))
        timer_text = self.font_body.render(f"{self.elapsed:0.1f}s", True, TEXT_MUTED)
        timer_rect = timer_text.get_rect(midright=(1126, 57))
        self.screen.blit(timer_text, timer_rect)

    def _draw_board(self) -> None:
        pygame.draw.rect(self.screen, PLY, BOARD_RECT, border_radius=38)
        pygame.draw.rect(self.screen, PLY_DARK, BOARD_RECT, width=3, border_radius=38)
        pygame.draw.rect(self.screen, CUT, PLAY_RECT, border_radius=26)
        pygame.draw.rect(self.screen, CUT_EDGE, PLAY_RECT, width=2, border_radius=26)

        for i in range(18):
            y = PLAY_RECT.top + 10 + i * 28
            points = []
            for x in range(PLAY_RECT.left + 8, PLAY_RECT.right - 8, 26):
                wiggle = ((x + i * 17) % 90) / 90.0
                points.append((x, y + int(3 * (wiggle - 0.5))))
            if len(points) > 1:
                pygame.draw.lines(self.screen, (235, 228, 212), False, points, 1)

        finish_band = self._rect_to_world(pygame.Rect(220, 132, 840, 46))
        pygame.draw.rect(self.screen, GREEN_SOFT, finish_band, border_radius=9)
        pygame.draw.rect(self.screen, (154, 190, 155), finish_band, width=1, border_radius=9)
        finish_inner = self._rect_to_world(pygame.Rect(250, 145, 780, 16))
        pygame.draw.rect(self.screen, GREEN, finish_inner, border_radius=8)

        wall_lines = [
            (self._to_world(190, 150), self._to_world(180, 250)),
            (self._to_world(180, 250), self._to_world(200, 360)),
            (self._to_world(200, 360), self._to_world(180, 490)),
            (self._to_world(180, 490), self._to_world(205, 615)),
            (self._to_world(1090, 150), self._to_world(1102, 250)),
            (self._to_world(1102, 250), self._to_world(1084, 360)),
            (self._to_world(1084, 360), self._to_world(1102, 490)),
            (self._to_world(1102, 490), self._to_world(1078, 615)),
        ]
        for a, b in wall_lines:
            pygame.draw.line(self.screen, PLY_DARK, a, b, 10)
            pygame.draw.line(self.screen, CUT_EDGE, a, b, 6)

        for x in DESIGN_LANE_XS:
            lane_rect = self._rect_to_world(pygame.Rect(x - 22, 520, 44, 80))
            launcher_rect = self._rect_to_world(pygame.Rect(x - 8, 492, 16, 42))
            pygame.draw.rect(self.screen, (236, 242, 252), lane_rect, border_radius=18)
            pygame.draw.rect(self.screen, (112, 149, 213), lane_rect, width=2, border_radius=18)
            pygame.draw.rect(self.screen, BLUE, launcher_rect, border_radius=8)

        for points in self.triangles:
            pygame.draw.polygon(self.screen, TRIANGLE, points)
            pygame.draw.polygon(self.screen, RAIL, points, width=1)

        for a, b, width in self.rails:
            shadow_a = (a[0] + 2, a[1] + 2)
            shadow_b = (b[0] + 2, b[1] + 2)
            pygame.draw.line(self.screen, RAIL_SHADOW, shadow_a, shadow_b, max(2, width // 3))
            pygame.draw.line(self.screen, RAIL, a, b, width)

        for x, y, radius in self.pegs:
            pygame.draw.circle(self.screen, PEG, (x, y), radius)
            pygame.draw.circle(self.screen, RAIL, (x, y), radius, width=1)

        for x, y, radius in self.bumpers:
            pygame.draw.circle(self.screen, BUMPER, (x, y), radius)
            pygame.draw.circle(self.screen, RAIL, (x, y), radius, width=2)

        for marble in self.marbles:
            if marble.finished:
                continue
            pos = (int(marble.body.position.x), int(marble.body.position.y))
            pygame.draw.circle(self.screen, marble.color, pos, 12)
            pygame.draw.circle(self.screen, (255, 255, 255), pos, 12, width=2)

        self._draw_controls_bar()

    def _draw_controls_bar(self) -> None:
        bar = pygame.Rect(70, 676, 1140, 44)
        pygame.draw.rect(self.screen, PANEL_BG, bar, border_radius=18)
        pygame.draw.rect(self.screen, HEADER_STROKE, bar, width=1, border_radius=18)

        labels = [
            ("Preset", (286, 693)),
            ("Density", (594, 693)),
            ("Speed", (774, 693)),
            ("Chaos", (1026, 693)),
        ]
        for text, pos in labels:
            label_surface = self.font_small.render(text, True, TEXT_MUTED)
            self.screen.blit(label_surface, pos)

        for x in (280, 584, 764, 1018):
            pygame.draw.line(self.screen, HEADER_STROKE, (x, 684), (x, 712), 1)

        density_box = pygame.Rect(690, 688, 32, 24)
        pygame.draw.rect(self.screen, BUTTON_BG, density_box, border_radius=10)
        pygame.draw.rect(self.screen, BUTTON_STROKE, density_box, width=1, border_radius=10)
        density_value = self.font_small.render(str(self.density), True, TEXT)
        density_value_rect = density_value.get_rect(center=density_box.center)
        self.screen.blit(density_value, density_value_rect)

        for button in self.buttons:
            active = False
            if button.group == "preset":
                active = button.value == self.preset
            elif button.group == "speed":
                active = button.value == self.speed
            elif button.group == "chaos":
                active = button.value == self.chaos
            button.draw(self.screen, self.font_small, active)

    def _draw_debug(self) -> None:
        for checkpoint_y in DESIGN_CHECKPOINT_YS:
            a = self._to_world(PLAY_RECT.left + 20, checkpoint_y)
            b = self._to_world(PLAY_RECT.right - 20, checkpoint_y)
            pygame.draw.line(
                self.screen,
                (140, 170, 210),
                a,
                b,
                1,
            )
        debug = self.font_small.render("DEBUG", True, (60, 90, 130))
        self.screen.blit(debug, (1160, 98))

    def run(self) -> None:
        accumulator = 0.0
        while True:
            frame_dt = self.clock.tick(FPS) / 1000.0
            accumulator += min(frame_dt, 0.05)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit(0)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_r:
                        self.reset_world(generate_new_seed=True)
                    elif event.key == pygame.K_s:
                        self.start_race()
                    elif event.key == pygame.K_d:
                        self.debug = not self.debug
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.handle_click(event.pos)

            while accumulator >= PHYSICS_DT:
                self.update(PHYSICS_DT)
                accumulator -= PHYSICS_DT

            self.draw()


def main() -> None:
    Game().run()


if __name__ == "__main__":
    main()
