"""
SmartCart - AI Supermarket Route Planner
AI with Python course project

Run:  python3 main.py
"""

import pygame

from ui import App, WIDTH, HEIGHT


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("SmartCart - AI Supermarket Route Planner")
    clock = pygame.time.Clock()
    app = App(screen)

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            else:
                app.handle_event(event)
        app.update(dt)
        app.draw()
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
