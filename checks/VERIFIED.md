# 重开复验 · 星砂匠

以下命令均从本件根目录运行。环境为 Linux x86_64、Python 3.12.3、Blender 4.5.18 LTS，已将 BLENDER 变量指向本地可执行文件。每次均使用两个线程、出厂设置、离线和禁用自动执行模式。结果来自实测，距离、角度的末位可能随平台略有变化。

两份故障副本只用于反证。运行第三条命令前已退出创建答卷的 Blender 进程。

## 原件与蒙皮

```sh
python3 checks/grade.py --audit SandKeeper.blend
```

```text
Blender 4.5.18 LTS | Python 3.12.3 | Linux x86_64 | frame 1 | m
SOURCE meshes=1300 curves=410 materials=41 cameras=5 external=0 actions=0
RIG bones=66 weighted=342 subdivision=275 solidify=44 mirror=1 geometry_nodes=0
WRIST_MM bone=32.342 forearm_max=34.169 palm_max=32.525 fingertip=32.342 max_error=0.00019
MOVED_HANDLE_WORLD 0.4899999 -0.3600000 1.2009999
MOVED_HINGE_WORLD 0.7144745 -0.2702221 1.7059040
MOVED_EYELET_WORLD 0.7144745 -0.2702221 1.7059040
FINGER_MM evaluated_index=1249 travel=9.173 handle_drift=0.000000
ORB_WORLD 0.5945343 -0.3526399 1.8379909
TARGET_WORLD 0.5945343 -0.3526399 1.8379909
orb 0.000000 mm <= 5 OK
gaze.L 0.000097 deg <= 3 OK
gaze.R 0.000148 deg <= 3 OK
grip 0.000262 mm <= 3 OK
hinge 0.000000 mm <= 3 OK
glass_up 0.000000 deg <= 2 OK
assembly 0.000214 mm <= 3 OK
sole.L 0.000012 mm < 1 OK
sole.R 0.000012 mm < 1 OK
DIGIT_RADIAL_GAPS_MM 0.876 0.112 0.481 0.380 0.602
PASS audit
```

## 创建参考答卷

```sh
python3 checks/pose.py Answer.blend
```

```text
COPY valid
WRIST_WORLD 0.5185605 -0.2695390 1.2743453
SIGHT_WORLD 0.5945343 -0.3526399 1.9579909
```

## 重新打开答卷评分

```sh
python3 checks/grade.py Answer.blend
```

```text
Blender 4.5.18 LTS | Python 3.12.3 | Linux x86_64 | frame 1 | m
ORB_WORLD 0.5945342 -0.3526399 1.9579908
TARGET_WORLD 0.5945343 -0.3526399 1.9579909
orb 0.000169 mm <= 5 OK
gaze.L 0.000126 deg <= 3 OK
gaze.R 0.000028 deg <= 3 OK
grip 0.000367 mm <= 3 OK
hinge 0.000000 mm <= 3 OK
glass_up 0.000000 deg <= 2 OK
assembly 0.000133 mm <= 3 OK
sole.L 0.000012 mm < 1 OK
sole.R 0.000012 mm < 1 OK
DIGIT_RADIAL_GAPS_MM 0.876 0.112 0.481 0.380 0.602
PASS read
```

## 重新创建并复核三种情况

```sh
python3 checks/trials.py
```

```text
CASE valid | PASS | eyes_deg=0.000126,0.000028 glass_deg=0.000000 orb_mm=0.000169
CASE eyes | gaze.L,gaze.R | eyes_deg=10.701264,10.103128 glass_deg=0.000000 orb_mm=0.000169
CASE pendulum | glass_up | eyes_deg=0.000126,0.000028 glass_deg=6.000027 orb_mm=0.000169
PASS saved copies 3/3
```
