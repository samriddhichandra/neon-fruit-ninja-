"""Game entities and small geometry helpers."""

import math
import random
from dataclasses import dataclass

GRAVITY = 620
FRUIT_COLORS = [(255, 70, 105), (255, 165, 35), (170, 75, 255),
                (60, 230, 135), (255, 215, 55)]


@dataclass
class Fruit:
    x: float
    y: float
    vx: float
    vy: float
    radius: int
    color: tuple
    kind: str = "fruit"
    sliced: bool = False
    spin: float = 0.0

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += GRAVITY * dt
        self.spin += self.vx * dt * 0.025

    def draw(self, surface, pygame):
        if self.sliced:
            return
        radius = self.radius
        pad = radius + 24
        glow = pygame.Surface((pad * 2, pad * 2), pygame.SRCALPHA)
        center = pad
        if self.kind == "bomb":
            pygame.draw.circle(glow, (255, 35, 75, 28), (center, center), radius + 20)
            pygame.draw.circle(glow, (255, 40, 90, 75), (center, center), radius + 10)
            pygame.draw.circle(glow, (32, 17, 39), (center, center), radius)
            pygame.draw.circle(glow, (255, 55, 120), (center, center), radius, 3)
            pygame.draw.arc(glow, (255, 140, 190), (center-radius+6, center-radius+6,
                           2*(radius-6), 2*(radius-6)), 0.2, 2.5, 2)
            pygame.draw.line(glow, (255, 190, 75), (center + 3, center - radius + 2),
                             (center + 13, center - radius - 9), 4)
            pygame.draw.circle(glow, (255, 225, 155), (center + 14, center - radius - 10), 4)
            pygame.draw.circle(glow, (255, 75, 115), (center - 8, center - 3), 3)
            pygame.draw.circle(glow, (255, 75, 115), (center + 8, center - 3), 3)
            pygame.draw.arc(glow, (255, 75, 115), (center - 9, center - 3, 18, 13), 3.4, 6.0, 2)
        else:
            # Distinct silhouettes are selected by fruit color, with a glossy
            # inset, rim highlight, leaf and small sparkle for a polished look.
            palette_index = min(range(len(FRUIT_COLORS)),
                                key=lambda i: sum((self.color[c] - FRUIT_COLORS[i][c]) ** 2 for c in range(3)))
            shape = palette_index
            pygame.draw.circle(glow, (*self.color, 25), (center, center), radius + 20)
            pygame.draw.circle(glow, (*self.color, 70), (center, center), radius + 11)
            if shape == 1:  # citrus: segmented orange
                pygame.draw.circle(glow, self.color, (center, center), radius)
                for angle in range(0, 360, 45):
                    radians = math.radians(angle)
                    end = (center + int(math.cos(radians) * (radius - 3)),
                           center + int(math.sin(radians) * (radius - 3)))
                    pygame.draw.line(glow, (255, 218, 145), (center, center), end, 1)
                pygame.draw.circle(glow, (255, 235, 190), (center, center), 4)
            elif shape == 2:  # plum: jewel cut
                points = [(center + int(math.cos(a) * radius), center + int(math.sin(a) * radius))
                          for a in [math.radians(v) for v in range(0, 360, 45)]]
                pygame.draw.polygon(glow, self.color, points)
                pygame.draw.polygon(glow, (220, 175, 255), points, 2)
            elif shape == 3:  # lime: juicy oval
                pygame.draw.ellipse(glow, self.color, (center-radius, center-radius+3,
                                                        radius*2, radius*2-6))
                pygame.draw.ellipse(glow, (195, 255, 205), (center-radius+5, center-radius+8,
                                                             radius-2, radius-7), 2)
            elif shape == 4:  # lemon: tapered citrus
                pts = [(center-radius-3, center), (center-radius//2, center-radius//2),
                       (center+radius//2, center-radius//2), (center+radius+3, center),
                       (center+radius//2, center+radius//2), (center-radius//2, center+radius//2)]
                pygame.draw.polygon(glow, self.color, pts)
                pygame.draw.polygon(glow, (255, 245, 175), pts, 2)
            else:  # apple/dragonfruit
                pygame.draw.circle(glow, self.color, (center, center+2), radius)
                pygame.draw.ellipse(glow, tuple(max(0, c-25) for c in self.color),
                                    (center-radius+3, center-2, radius*2-6, radius))
                pygame.draw.polygon(glow, (255, 120, 180),
                                   ((center-radius+3, center-7), (center-radius-5, center-15),
                                    (center-radius+8, center-14)))
            pygame.draw.ellipse(glow, (255, 255, 255, 105),
                                (center - radius//2, center - radius//2, radius//2, radius//3))
            pygame.draw.ellipse(glow, (90, 255, 190), (center - 3, center - radius - 8, 18, 10))
            pygame.draw.line(glow, (130, 255, 205), (center + 3, center - radius + 1),
                             (center + 7, center - radius - 8), 2)
            pygame.draw.circle(glow, (255, 255, 255), (center + radius//2, center - radius//2), 2)
        surface.blit(glow, (int(self.x) - center, int(self.y) - center),
                     special_flags=pygame.BLEND_PREMULTIPLIED)


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    color: tuple
    life: float = 0.55

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += 300 * dt
        self.life -= dt

    def draw(self, surface, pygame):
        if self.life > 0:
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)),
                               max(1, int(5 * self.life / 0.55)))


def segment_distance(px, py, ax, ay, bx, by):
    abx, aby = bx - ax, by - ay
    denom = abx * abx + aby * aby
    if denom == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / denom))
    return math.hypot(px - (ax + t * abx), py - (ay + t * aby))


def add_burst(particles, x, y, color, amount=18):
    for _ in range(amount):
        angle, speed = random.random() * math.tau, random.uniform(80, 300)
        particles.append(Particle(x, y, math.cos(angle) * speed,
                                  math.sin(angle) * speed, color))


def spawn_wave(fruits, elapsed, width, height):
    for _ in range(random.choices([1, 2, 3], weights=[5, 4, 1])[0]):
        x, y = random.randint(150, width - 150), height + random.randint(15, 90)
        vx = random.uniform(-190, 190)
        vy = random.uniform(-850, -680) - min(elapsed * 3, 100)
        bomb = random.random() < min(0.12 + elapsed * 0.0015, 0.24)
        fruits.append(Fruit(x, y, vx, vy, random.randint(27, 36),
                            random.choice(FRUIT_COLORS), "bomb" if bomb else "fruit"))
