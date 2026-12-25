"""The levels with two screens: which two functions draw them, where the door is, where the plates go. New ones are added here."""
import shops_3 as A
import shops_4 as B
import shops_5 as C
import shops_6 as D
import shops_7 as E

LEVELS = {
    '1-5': dict(zones=(C.shop_1_5_a, C.shop_1_5_b), door=dict(front='door_alley', cell=[0, 12], zone=1, yaw=90), places=dict(plates=[[0, 6], [11, 6], [0, 10]], wash=[3, 7], washed=[2, 7])),
    '1-6': dict(zones=(C.shop_1_6_a, C.shop_1_6_b), door=dict(front='door_alley', cell=[8, 0], zone=0), places=dict(plates=[[12, 3], [12, 4], [12, 8]], wash=[3, 7], washed=[2, 7])),
    '3-6': dict(zones=(D.shop_3_6_a, D.shop_3_6_b), door=None, stands=True, places=dict(plates=[[13, 0], [21, 0]], wash=[22, 2], washed=[22, 1])),
    '4-5': dict(zones=(A.shop_4_5_a, A.shop_4_5_b), door=dict(front='door_pizza', cell=[6, 0], zone=0), places=dict(plates=[[0, 6], [11, 6]], wash=[7, 7], washed=[8, 7])),
    '4-6': dict(zones=(A.shop_4_6_a, A.shop_4_6_b), door=dict(front='door_pizza', cell=[9, 0], zone=0), places=dict(plates=[[0, 4], [0, 5]], wash=[9, 7], washed=[10, 7])),
    '5-5': dict(zones=(B.shop_5_5_a, B.shop_5_5_b), door=dict(front='door_bay', cell=[6, 0], zone=0), places=dict(plates=[[0, 6], [11, 6]], wash=[11, 8], washed=[11, 9])),
    '5-6': dict(zones=(E.shop_5_6_a, E.shop_5_6_b), door=dict(front='door_bay', cell=[8, 0], zone=0), places=dict(plates=[[0, 6], [12, 6]], wash=[0, 8], washed=[0, 9])),
}
