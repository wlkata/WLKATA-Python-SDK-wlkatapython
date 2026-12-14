"""Shared status sample lines for parser and mock-transport tests."""

# Mirobot family full pose ("?" query) for get_status / get_angle / ...
MIROBOT_IDLE = (
    "<Idle,Angle(ABCDXYZ):1,2,3,4,5,6,7,"
    "Cartesian coordinate(XYZ RxRyRz):10,20,30,0,0,0,"
    "Pump PWM:0,Valve PWM:0,Motion_MODE:0>"
)
# Mirobot family o103 motion-state replies (get_state / wait_until_idle)
MIROBOT_STATE_IDLE = "State,Idle,1"
MIROBOT_STATE_HOLD = "State,Hold,0"
MIROBOT_STATE_RUN = "State,Run,4"
MIROMAX_IDLE = (
    "<Idle|Cartesian:10,20,30,0,0,0,0|Angle:1,2,3,4,5,6,7>"
)
HAROBOT_IDLE = (
    "<Idle,Cartesian:10,20,30,0,0,0,0,Angle:1,2,3,4,5,6,7>"
)
MS4220_IDLE = "<Idle,WPos:12.5,S0:0,S1:1,S2:0>"
