from gpiozero import LED
from time import sleep

red = LED(17)
yellow = LED(27)
green = LED (22)

while True:
	print("RED ON")
	red.on()
	yellow.off()
	green.off()
	sleep(3)

	print("YELLOW ON")  
	red.off()
	yellow.on()
	green.off()
	sleep(1)

	print("GREEN ON")
	red.off()
	yellow.off()
	green.on()
	sleep(3)



