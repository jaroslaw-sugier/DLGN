# Previous ver. 1.0:
#   UART protocol = cmd X"01" to request a new frame, read 3B header + 2pos_x|y + 28*28/8B img data + 2*10B scores
# This file (ver. 1.1):
#   refresh the window after receing a full packet (no timer(FPS))

import pygame
import serial
import numpy as NP
import time


IMG_SIZE = 28
SCALE = 20

COM = "COM9"
COM_BPS = 921600
DBG_NO_COM = False

################ WINDOW LAYOUT ################
MARGIN   = 40
LABELS   = 30   # h-spacing btw img and bars
BARS_LEN = 800

#################  DATA PACKET  ################
BUF_LEN = 3 + 2 + 28*28//8 + 2*10   # header + pos_x|y + img data + scores
SCORES_BASEIDX = 5 + 28*28//8

################## COMPUTED ###################
IMG_W      = IMG_SIZE * SCALE
IMG_H      = IMG_SIZE * SCALE
WND_WIDTH  = MARGIN + IMG_W + MARGIN + LABELS + BARS_LEN + MARGIN
WND_HEIGHT = MARGIN + IMG_H + MARGIN
BARS_LEFT  = MARGIN + IMG_W + MARGIN + LABELS
BARS_TOP   = MARGIN
BARS_VSPACING = IMG_H // 10
BARS_VSEP     = BARS_VSPACING // 5
PACKET_RX_TIME = 10 * BUF_LEN / COM_BPS


##################   MAIN   ###################
def main() -> None:
    
    # Flag to toggle softmax display of scores via left mouse click
    SOFTMAX = False
    
    if DBG_NO_COM == False:
        # UART: open the port
        ser = serial.Serial(COM, COM_BPS, timeout=1)

    # Pygame initialization and window setup
    pygame.init()
    screen = pygame.display.set_mode((WND_WIDTH, WND_HEIGHT), depth=32)
    pygame.display.set_caption("DLGN via UART link")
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
    # Frame around the image
    pygame.draw.rect(screen, color=(0,0,0), rect=(MARGIN - 1, MARGIN - 1, IMG_W + 2, IMG_H + 2), width=1)

    # Labels for the class bars
    for i in range(10):
        label = font.render(str(i), True, (0, 0, 0))
        screen.blit(label, (MARGIN + IMG_W + MARGIN + LABELS // 2 - label.get_width() * 0.7, MARGIN + i * BARS_VSPACING + BARS_VSEP // 2))

    # Arrays for the results
    buf = bytearray(BUF_LEN)
    scores          = NP.zeros(10)
    scores_rel      = NP.zeros(10)
    scores_e        = NP.zeros(10)
    scores_softmax  = NP.zeros(10)
    
    SoftmaxInputRange = 10   # contorlled via kbd UP / DN

    ############################ The main loop for frame displays; refresh frequency depends on events / UART RX (Refresh flag )
    Refresh = True  # force refresh at the first iteration
    while True:
        # Check events
        for event in pygame.event.get():
            if event.type == pygame.QUIT or \
               (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                # Quit the program gracefully
                if DBG_NO_COM == False:
                    ser.close()
                pygame.quit()
                return
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_s or \
                 event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # S or LMB = toggle the SOFTMAX flag
                SOFTMAX = not SOFTMAX
                Refresh = True
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_UP and SOFTMAX:
                # UP = increase the input range for softmax calculation
                SoftmaxInputRange += 1
                Refresh = True
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_DOWN and SOFTMAX:
                # DN = decrease the input range for softmax calculation
                SoftmaxInputRange = max(1, SoftmaxInputRange - 1)
                Refresh = True
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_HOME and SOFTMAX:
                # Home = reset the input range for softmax calculation
                SoftmaxInputRange = 10
                Refresh = True

        if DBG_NO_COM == False:
            # Check UART RX
            if ser.in_waiting > 0:
                while ser.in_waiting > BUF_LEN:
                    ser.read( BUF_LEN )         # discard old packets
                while ser.in_waiting < BUF_LEN:
                    time.sleep(PACKET_RX_TIME) # wait for a complete packet
                buf = ser.read( BUF_LEN )       # read the packet
                Refresh = True

        # Loop back if no refresh is needed
        if Refresh == False:
            continue

        ################ Refresh the window acdcording to the packet
        # Draw the img
        screen.fill(img_bg_color, rect=(MARGIN, MARGIN, IMG_W, IMG_H))  # erase img background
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
        score_min    = 65535
        score_max    = 0
        score_2ndmax = 0
        for i in range( 10 ):
            if DBG_NO_COM:
                scores[i] = 100 + i * 50
            else:
                scores[i] = int.from_bytes(buf[SCORES_BASEIDX + i * 2 : SCORES_BASEIDX + (i+1) * 2], byteorder='little', signed=False)
            if scores[i] < score_min:
                score_min = scores[i]
            if scores[i] > score_max:
                score_2ndmax = score_max
                score_max = scores[i]
            elif scores[i] > score_2ndmax:
                score_2ndmax = scores[i]

        # Erase score bars and the max label
        screen.fill(bars_bg_color, rect=(BARS_LEFT, BARS_TOP, BARS_LEN, 10 * BARS_VSPACING))
        screen.fill(wnd_bg_color,  rect=(BARS_LEFT, 0, BARS_LEN, MARGIN))
        # Draw score bars 7 the max value label
        if SOFTMAX:
            # softmax (real values)
            scores = ( scores - score_min ) / (score_max - score_min) * SoftmaxInputRange;
            scores_e = NP.exp(scores)
            scores_softmax = scores_e / NP.sum(scores_e)
            for i in range(10):
                pygame.draw.rect(screen, color=bars_fg_color, rect=(BARS_LEFT, BARS_TOP + i * BARS_VSPACING + BARS_VSEP // 2, scores_softmax[i] * BARS_LEN, BARS_VSPACING - BARS_VSEP), width=0)
            # input range
            label = font_small.render(f"SOFTMAX  (input scaled to 0-{SoftmaxInputRange})", True, (0, 0, 0))
            screen.blit(label, (MARGIN + IMG_W + MARGIN + LABELS, MARGIN - label.get_height()))
            # max
            label = font_small.render(f"{NP.max(scores_softmax):.8f}", True, (0, 0, 0))
            screen.blit(label, (MARGIN + IMG_W + MARGIN + LABELS + BARS_LEN - label.get_width(), MARGIN - label.get_height()))
        else:
            # scores from one's counting (int values)
            score_range = score_max - score_min
            for i in range(10):
                if score_max > score_min:
                    scores_rel[i] = (scores[i] - score_min) / score_range
                else:
                    scores_rel[i] = 0
            for i in range(10):
                pygame.draw.rect(screen, color=bars_fg_color, rect=(BARS_LEFT, BARS_TOP + i * BARS_VSPACING + BARS_VSEP // 2, scores_rel[i] * BARS_LEN, BARS_VSPACING - BARS_VSEP), width=0)
            # score range
            label = font_small.render(f"SCORES  (values minus MIN={int(score_min)})", True, (0, 0, 0))
            screen.blit(label, (MARGIN + IMG_W + MARGIN + LABELS, MARGIN - label.get_height()))
            # max
            label = font_small.render(f"0 | ... | {int(score_2ndmax - score_min)} | {int(score_max - score_min)}", True, (0, 0, 0))
            screen.blit(label, (MARGIN + IMG_W + MARGIN + LABELS + BARS_LEN - label.get_width(), MARGIN - label.get_height()))

        # Update the display
        pygame.display.flip()
        Refresh = False
        ############################ end of the main loop


if __name__ == "__main__":
    main()
