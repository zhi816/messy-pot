"""The levels with two screens: which two functions draw them, where the door is, where the plates go. New ones are added here."""
import shops_3 as A

LEVELS = {
    '4-5': dict(zones=(A.shop_4_5_a, A.shop_4_5_b), door=dict(front='door_pizza', cell=[6, 0], zone=0), places=dict(plates=[[0, 6], [11, 6]], wash=[7, 7], washed=[8, 7])),
    '4-6': dict(zones=(A.shop_4_6_a, A.shop_4_6_b), door=dict(front='door_pizza', cell=[9, 0], zone=0), places=dict(plates=[[0, 4], [0, 5]], wash=[9, 7], washed=[10, 7])),
}
