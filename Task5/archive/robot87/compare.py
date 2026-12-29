"""Arithmetic illustration for personal notes. No model or robot is run."""
for value in (0.25,0.8):
    reward,discount,next_value=0.0,0.9,0.7
    target=reward+discount*next_value
    print(f'V={value:.2f} target={target:.2f} one-step TD error={target-value:+.2f}')
print('同一个一步目标，对不同预期给出不同符号。此处是教学算例，不能代替真实策略评价。')
