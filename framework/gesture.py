def swipe_up(dx,dy):
    return dy <= -42 and -dy >= abs(dx)*1.25

def swipe_down(dx,dy):
    return swipe_up(dx,-dy)
