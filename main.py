"""Entry point and Pygame screens for Neon Fruit Ninja."""

import sys
import math
import random
import pygame

from camera_tracker import CameraTracker
from entities import Fruit, add_burst, segment_distance, spawn_wave

WIDTH, HEIGHT, FPS = 1000, 700, 60
CAMERA_INDEX, TRAIL_LENGTH = 0, 13
BG = (14, 9, 22)
CYAN, PINK, SOFT_PINK, WHITE = (0, 245, 212), (255, 42, 133), (255, 194, 226), (250, 239, 250)
MUTED, PANEL, DEEP = (174, 151, 190), (29, 17, 39), (20, 12, 29)


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("NEON FRUIT NINJA // Computer Vision Arcade")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 21, bold=True)
        self.small = pygame.font.SysFont("consolas", 14)
        self.big = pygame.font.SysFont("consolas", 46, bold=True)
        # Segoe Script is optional on some systems; keep display titles compact
        # and use a known font family so the login card layout stays predictable.
        self.title_font = pygame.font.SysFont("segoeprint", 38, bold=True)
        self.camera = CameraTracker(CAMERA_INDEX)
        self.fruits, self.particles, self.trail = [], [], []
        self.score, self.combo = 0, 0
        self.elapsed, self.spawn_timer = 0.0, 0.0
        self.paused = False
        self.started = False
        self.username = ""
        self.login_active = True
        self.login_buffer = ""
        self.finger = self.last_finger = None
        self.visual_time = 0.0
        self.score_popups = []
        self.stars = [(random.randrange(WIDTH), random.randrange(HEIGHT), random.choice((1, 1, 2)))
                      for _ in range(60)]

    def text(self, label, font, color, pos, centered=False):
        image = font.render(label, True, color)
        rect = image.get_rect()
        rect.center = pos if centered else rect.center
        if not centered:
            rect.topleft = pos
        self.screen.blit(image, rect)

    def glass_card(self, rect, radius=18, fill=(30, 18, 43, 224), border=SOFT_PINK):
        glow = pygame.Surface((rect.width + 20, rect.height + 20), pygame.SRCALPHA)
        pygame.draw.rect(glow, (*border, 30), (8, 8, rect.width + 4, rect.height + 4),
                         border_radius=radius + 5)
        self.screen.blit(glow, (rect.x - 10, rect.y - 10))
        card = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(card, fill, card.get_rect(), border_radius=radius)
        pygame.draw.rect(card, (*border, 210), card.get_rect(), 1, border_radius=radius)
        self.screen.blit(card, rect.topleft)

    def pill(self, label, rect, active=False):
        color = CYAN if active else PINK
        glow = pygame.Surface((rect.width + 18, rect.height + 18), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (*color, 35), glow.get_rect())
        self.screen.blit(glow, (rect.x - 9, rect.y - 9))
        pygame.draw.rect(self.screen, (*color, 30), rect, border_radius=rect.height // 2)
        pygame.draw.rect(self.screen, color, rect, 1, border_radius=rect.height // 2)
        self.text(label, self.small, WHITE if active else SOFT_PINK, rect.center, True)

    def sparkle(self, x, y, color=SOFT_PINK, size=7):
        pygame.draw.line(self.screen, color, (x - size, y), (x + size, y), 2)
        pygame.draw.line(self.screen, color, (x, y - size), (x, y + size), 2)
        pygame.draw.circle(self.screen, WHITE, (x, y), 2)

    def events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if not self.started:
                    if event.key == pygame.K_RETURN:
                        self.username = self.login_buffer.strip() or "Player"
                        self.started = True
                    elif event.key == pygame.K_BACKSPACE:
                        self.login_buffer = self.login_buffer[:-1]
                    elif event.key == pygame.K_TAB:
                        self.login_active = not self.login_active
                    elif self.login_active and event.unicode.isprintable() and len(self.login_buffer) < 18:
                        self.login_buffer += event.unicode
                elif event.key == pygame.K_p:
                    self.paused = not self.paused
        return True

    def reset(self):
        self.fruits.clear()
        self.particles.clear()
        self.trail.clear()
        self.score, self.combo = 0, 0
        self.elapsed, self.spawn_timer = 0.0, 0.0
        self.paused = False
        self.last_finger = None

    def update(self, dt):
        self.visual_time += dt
        self.finger = self.camera.update((WIDTH, HEIGHT))
        if self.finger is not None:
            self.trail = (self.trail + [self.finger])[-TRAIL_LENGTH:]
        else:
            self.trail = self.trail[-3:]
        if not self.started or self.paused:
            self.last_finger = self.finger
            return

        self.elapsed += dt
        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            spawn_wave(self.fruits, self.elapsed, WIDTH, HEIGHT)
            self.spawn_timer = max(0.48, 1.05 - self.elapsed * 0.006)
        for fruit in self.fruits:
            fruit.update(dt)

        if self.finger is not None and self.last_finger is not None:
            ax, ay = self.last_finger
            bx, by = self.finger
            if ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 > 2:
                for fruit in self.fruits:
                    if fruit.sliced or segment_distance(fruit.x, fruit.y, ax, ay, bx, by) >= fruit.radius + 14:
                        continue
                    fruit.sliced = True
                    if fruit.kind == "bomb":
                        add_burst(self.particles, fruit.x, fruit.y, (255, 55, 95), 28)
                    else:
                        self.combo += 1
                        points = 10 + (5 if self.combo >= 3 else 0)
                        self.score += points
                        self.score_popups.append([fruit.x, fruit.y, f"+{points}", 0.75])
                        add_burst(self.particles, fruit.x, fruit.y, fruit.color, 22)
        self.last_finger = self.finger

        self.fruits = [f for f in self.fruits if not f.sliced and f.y < HEIGHT + 130]
        for particle in self.particles:
            particle.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]
        for popup in self.score_popups:
            popup[1] -= 42 * dt
            popup[3] -= dt
        self.score_popups = [popup for popup in self.score_popups if popup[3] > 0]

    def draw_background(self):
        self.screen.fill(BG)
        grid = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for x in range(0, WIDTH, 40):
            pygame.draw.line(grid, (255, 194, 226, 9), (x, 0), (x, HEIGHT))
        for y in range(0, HEIGHT, 40):
            pygame.draw.line(grid, (0, 245, 212, 8), (0, y), (WIDTH, y))
        self.screen.blit(grid, (0, 0))
        for x, y, radius in self.stars:
            twinkle = 95 + int(80 * (0.5 + 0.5 * math.sin(self.visual_time * 2 + x)))
            pygame.draw.circle(self.screen, (twinkle, 125, min(255, twinkle + 45)),
                               (x, y), radius)
        scan_y = int((self.visual_time * 34) % HEIGHT)
        scan = pygame.Surface((WIDTH, 3), pygame.SRCALPHA)
        scan.fill((0, 245, 212, 22))
        self.screen.blit(scan, (0, scan_y))
        self.sparkle(90, 154, PINK, 9)
        self.sparkle(895, 340, CYAN, 7)
        # Corner brackets add a quiet sci-fi HUD frame.
        for x, direction in ((18, 1), (WIDTH - 18, -1)):
            pygame.draw.line(self.screen, (*CYAN, 180), (x, 24), (x + 24 * direction, 24), 2)
            pygame.draw.line(self.screen, (*CYAN, 180), (x, 24), (x, 48), 2)
        pygame.draw.line(self.screen, (100, 54, 102), (34, HEIGHT - 24), (WIDTH - 34, HEIGHT - 24), 1)

    def draw_trail(self):
        if len(self.trail) < 2:
            return
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for i in range(1, len(self.trail)):
            alpha = int(35 + 210 * i / len(self.trail))
            width = max(2, int(3 + 10 * i / len(self.trail)))
            pygame.draw.line(overlay, (255, 42, 133, alpha // 3), self.trail[i - 1], self.trail[i], width + 8)
            pygame.draw.line(overlay, (0, 245, 212, alpha), self.trail[i - 1], self.trail[i], width)
            pygame.draw.circle(overlay, (180, 255, 255, alpha), self.trail[i], max(2, width // 3))
        self.screen.blit(overlay, (0, 0))

    def draw_game(self):
        self.draw_background()
        for fruit in self.fruits:
            fruit.draw(self.screen, pygame)
        for particle in self.particles:
            particle.draw(self.screen, pygame)
        for x, y, label, life in self.score_popups:
            alpha = min(255, int(255 * life / 0.75))
            popup = self.font.render(label, True, SOFT_PINK)
            popup.set_alpha(alpha)
            self.screen.blit(popup, (int(x), int(y)))
        self.draw_trail()
        if self.finger:
            pygame.draw.circle(self.screen, (30, 235, 255), self.finger, 8, 2)
            pygame.draw.circle(self.screen, WHITE, self.finger, 3)
        hud = pygame.Rect(24, 18, 590, 83)
        self.glass_card(hud, 16, (25, 15, 38, 220), PINK)
        self.text("NEON FRUIT NINJA", self.small, SOFT_PINK, (42, 27))
        self.text(f"{self.score:06d}", self.big, WHITE, (42, 46))
        self.pill(f"COMBO  x{self.combo}", pygame.Rect(260, 52, 132, 30), self.combo >= 3)
        meter = pygame.Rect(260, 87, 132, 4)
        pygame.draw.rect(self.screen, (78, 49, 86), meter, border_radius=3)
        fill_width = int(meter.width * (self.combo % 5) / 5)
        if fill_width:
            pygame.draw.rect(self.screen, CYAN if self.combo >= 3 else PINK,
                             (meter.x, meter.y, fill_width, meter.height), border_radius=3)
        self.text(f"PLAYER / {self.username}", self.small, CYAN, (420, 43))
        pulse = 0.5 + 0.5 * math.sin(self.visual_time * 4)
        dot_color = CYAN if self.finger else (180, int(120 + 50 * pulse), 150)
        pygame.draw.circle(self.screen, dot_color, (582, 71), 4)
        self.text("TRACKING" if self.finger else "SEARCHING", self.small, dot_color, (594, 64))
        self.pill("P  PAUSE", pygame.Rect(24, HEIGHT - 62, 110, 32))
        self.text("ESC / QUIT", self.small, MUTED, (148, HEIGHT - 53))
        self.text("HAND DETECTED" if self.finger else self.camera.gesture, self.small,
                  CYAN if self.finger else SOFT_PINK,
                  (WIDTH - 245, HEIGHT - 53))
        self.draw_camera_panel()
        if self.paused:
            self.text("PAUSED", self.title_font, SOFT_PINK, (WIDTH // 2, HEIGHT // 2), True)
    def draw_camera_panel(self):
        card = pygame.Rect(WIDTH - 250, 112, 220, 196)
        self.glass_card(card, 16, (24, 14, 38, 235), CYAN)
        self.text("LIVE / CAM 01", self.small, CYAN, (card.x + 12, card.y + 8))
        panel = pygame.Rect(card.x + 10, card.y + 31, card.width - 20, 128)
        preview = self.camera.pygame_preview(pygame, panel.size)
        if preview:
            self.screen.blit(preview, panel.topleft)
        else:
            pygame.draw.rect(self.screen, DEEP, panel, border_radius=9)
            self.text("CAMERA OFFLINE", self.small, WHITE, panel.center, True)
        gesture_color = (70, 255, 160) if self.camera.gesture not in ("NO HAND", "CAMERA UNAVAILABLE") else (255, 190, 70)
        self.sparkle(card.x + 17, card.bottom - 17, SOFT_PINK, 4)
        self.text(self.camera.gesture, self.small, SOFT_PINK, (card.x + 28, card.bottom - 26))
        if self.camera.gesture in ("NO HAND", "CAMERA UNAVAILABLE"):
            status = self.camera.tracking_status()
            short_status = status[:31] + "..." if len(status) > 34 else status
            self.text(short_status, self.small, MUTED, (card.x, card.bottom + 8))

    def draw_login(self):
        self.draw_background()
        card = pygame.Rect(112, 145, 590, 420)
        self.glass_card(card, 28, (28, 17, 42, 226), PINK)
        self.sparkle(155, 183, CYAN, 8)
        self.text("NEON FRUIT", self.title_font, SOFT_PINK, (card.centerx, 218), True)
        self.text("NINJA", self.title_font, PINK, (card.centerx, 265), True)
        self.text("PASTEL CYBER ARCADE  /  PLAYER LOGIN", self.small, CYAN,
                  (WIDTH // 2, 329), True)
        self.text("YOUR PLAYER NAME", self.small, WHITE, (card.x + 58, 382))
        box = pygame.Rect(card.x + 54, 408, 482, 54)
        pygame.draw.rect(self.screen, DEEP, box, border_radius=box.height // 2)
        pygame.draw.rect(self.screen, CYAN, box, 1, border_radius=box.height // 2)
        self.text(self.login_buffer + ("_" if self.login_active else ""), self.font, WHITE,
                  (box.x + 14, box.y + 12))
        self.pill("ENTER  /  START GAME", pygame.Rect(card.x + 155, 482, 280, 42), True)
        self.text("TYPE NAME  /  ENTER TO PLAY", self.small, MUTED,
                  (WIDTH // 2, 546), True)
        self.draw_camera_panel()

    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.035)
            running = self.events()
            self.update(dt)
            self.draw_game() if self.started else self.draw_login()
            pygame.display.flip()
        self.camera.close()
        pygame.quit()
        sys.exit()


def main():
    game = Game()
    if not game.camera.is_open:
        print("ERROR: Could not open webcam. Check CAMERA_INDEX in main.py.")
        pygame.quit()
        return
    game.run()


if __name__ == "__main__":
    main()
