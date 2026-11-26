import pygame
import serial
import numpy as NP

DBG_NO_COM = True     # for debugging w/out UART

SCALE = 20
FPS = 60
COM = "COM3"

IMG_SIZE = 28

################ WINDOW LAYOUT ################
MARGIN   = 40
LABELS   = 30   # h-spacing btw img and bars
BARS_LEN = 800

IMG_W      = IMG_SIZE * SCALE
IMG_H      = IMG_SIZE * SCALE
WND_WIDTH  = MARGIN + IMG_W + MARGIN + LABELS + BARS_LEN + MARGIN
WND_HEIGHT = MARGIN + IMG_H + MARGIN
BARS_LEFT  = MARGIN + IMG_W + MARGIN + LABELS
BARS_TOP   = MARGIN
BARS_VSPACING = IMG_H // 10
BARS_VSEP     = BARS_VSPACING // 5
################ /WINDOW LAYOUT ###############
BUF_LEN = 3 + 2 + 28*28//8 + 2*10   # header + pos_x|y + img data + scores
SCORES_BASEIDX = 5 + 28*28//8


def main() -> None:
    
    # Flag to toggle softmax display of scores via left mouse click
    SOFTMAX = False
    
    # Pygame initialization and window setup
    pygame.init()
    screen = pygame.display.set_mode((WND_WIDTH, WND_HEIGHT), depth=32)
    pygame.display.set_caption("DLGN UART link")
    clock = pygame.time.Clock()
    font       = pygame.font.SysFont("consolas", size = BARS_VSPACING - BARS_VSEP)
    font_small = pygame.font.SysFont("consolas", size = (BARS_VSPACING - BARS_VSEP) // 2)

    # Pre-map 32-bit native pixel colors
    wnd_bg_color = screen.map_rgb((200, 200, 200))
    img_bg_color = screen.map_rgb((255, 255, 255))
    img_fg_color = screen.map_rgb(( 24,  0,  0))
    img_cursor_color = screen.map_rgb((0, 0, 255))
    bars_bg_color = screen.map_rgb((255, 255, 255))
    bars_fg_color = screen.map_rgb((255, 0, 0))

    # Wnd background
    screen.fill(wnd_bg_color, rect=(0, 0, WND_WIDTH, WND_HEIGHT))
    # # Frame around the image
    # pygame.draw.rect(screen, color=(0,0,0), rect=(MARGIN - 1, MARGIN - 1, IMG_W + 2, IMG_H + 2), width=1)
    # Labels for the class bars
    for i in range(10):
        label = font.render(str(i), True, (0, 0, 0))
        screen.blit(label, (MARGIN + IMG_W + MARGIN + LABELS // 2 - label.get_width() // 2, MARGIN + i * BARS_VSPACING + BARS_VSEP // 2))

    # Arrays for score results
    scores = NP.zeros(10)
    scores_rel = NP.zeros(10)
    scores_e = NP.zeros(10)
    scores_softmax = NP.zeros(10)

    # UART: open serial port
    ser = serial.Serial(COM, 115200, timeout=0.05)

    # The main loop for frame displays; frequency controlled by FPS constant
    while True:

        # Img background: fill every frame
        screen.fill(img_bg_color, rect=(MARGIN, MARGIN, IMG_W, IMG_H))

        # UART: send the DLGN command
        ser.write( b"\x01" )
        # read the whole packet
        if DBG_NO_COM:
            buf = bytearray(BUF_LEN)
        else:
            buf = ser.read( BUF_LEN )

        # Draw img data in the window
        idx_byte = 5    # skip 3B header & pos_x|y
        idx_bit = 0
        for y in range(0, 28*SCALE, SCALE):
            for x in range(0, 28*SCALE, SCALE):
                # get pixel color and fill if foreground
                if ( buf[idx_byte] >> idx_bit ) & 1  == 1:
                    screen.fill(img_fg_color, rect=(MARGIN + x, MARGIN + y, SCALE, SCALE))
                # increment the pixel index
                if idx_bit == 7:
                    idx_byte += 1
                    idx_bit = 0
                else:
                    idx_bit += 1
        # cursor rectangle
        cursor_X = buf[3]
        cursor_Y = buf[4]
        pygame.draw.rect(screen, color=img_cursor_color, rect=(MARGIN + cursor_X*SCALE, MARGIN + cursor_Y*SCALE, SCALE, SCALE), width=SCALE//4)

        # Get score data
        score_min = 65535
        score_max = 0
        for i in range( 10 ):
            #scores[i] = int.from_bytes(buf[SCORES_BASEIDX + i * 2 : SCORES_BASEIDX + (i+1) * 2], byteorder='little', signed=False)
            scores[ i ] = 100 + i * 50;
            if scores[i] < score_min:
                score_min = scores[i]
            if scores[i] > score_max:
                score_max = scores[i]

        # Erase score bars and max label
        screen.fill(bars_bg_color, rect=(BARS_LEFT, BARS_TOP, BARS_LEN, 10 * BARS_VSPACING))
        screen.fill(wnd_bg_color,  rect=(BARS_LEFT, 0, BARS_LEN, MARGIN))
        # Draw score bars
        if SOFTMAX:
            scores_e = NP.exp(scores - NP.min(scores))
            scores_softmax = scores_e / NP.sum(scores_e)
            for i in range(10):
                pygame.draw.rect(screen, color=bars_fg_color, rect=(BARS_LEFT, BARS_TOP + i * BARS_VSPACING + BARS_VSEP // 2, scores_softmax[i] * BARS_LEN, BARS_VSPACING - BARS_VSEP), width=0)
            # max value
            label = font_small.render(str(NP.max(scores_softmax)), True, (0, 0, 0))
            screen.blit(label, (MARGIN + IMG_W + MARGIN + LABELS + BARS_LEN - label.get_width(), MARGIN - label.get_height()))
        else:
            score_range = score_max - score_min
            for i in range(10):
                if score_max > score_min:
                    scores_rel[i] = (scores[i] - score_min) / score_range
                else:
                    scores_rel[i] = 0
            for i in range(10):
                pygame.draw.rect(screen, color=bars_fg_color, rect=(BARS_LEFT, BARS_TOP + i * BARS_VSPACING + BARS_VSEP // 2, scores_rel[i] * BARS_LEN, BARS_VSPACING - BARS_VSEP), width=0)
            # max value
            label = font_small.render(str(int(score_max - score_min)), True, (0, 0, 0))
            screen.blit(label, (MARGIN + IMG_W + MARGIN + LABELS + BARS_LEN - label.get_width(), MARGIN - label.get_height()))

        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                # Quit the program gracefully
                ser.close()
                pygame.quit()
                return
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Toggle the SOFTMAX flag on left mouse click
                SOFTMAX = not SOFTMAX

        # Update the window and sync to target FPS
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
