@echo off
cd C:\Users\Admin\Desktop\FYP_YOLO
call yolo-env1\Scripts\activate
C:\Users\Admin\Desktop\FYP_YOLO\yolo-env1\Scripts\yolo.exe predict model=yolov8n.pt source=0 project=FYP_YOLO name=webcam1 show=True
pause
