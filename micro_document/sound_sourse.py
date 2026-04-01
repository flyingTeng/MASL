# 本程序用于收集麦克风阵列的音频信息，并进行气体泄漏检测
import pyaudio
import numpy as np
from collections import Counter
import matplotlib.pyplot as plt
from scipy.signal import get_window

#####################################################################################
####################################初始化参数########################################
#####################################################################################

RESPEAKER_RATE = 16000  # Sample Rate 音频采样率
RESPEAKER_CHANNELS = 6  # change base on firmwares, default_firmware.bin as 1 or i6_firmware.bin as 6
USED_CHANNELS = 4       # 有多少个声道是具体使用的
RESPEAKER_WIDTH = 2     # 音频数据宽度，这里选择2字节
RESPEAKER_INDEX = 1     # 选择特定的音频输入设备，refer to input device id
CHUNK = 1024            # 音频块的大小

REMAIN_LENGTH = 10      # 保留的投票段数(越大越稳定，越小越灵敏)
SEG_NUM = 3             # 累计多少段之后做一次交叉相关(避免音频写入速度快于处理速度)
SEG_LEN = 500           # 每次用于交叉相关的采样点数量
OVERLAP = 50            # 每段信号数据之间的重叠部分的长度，增加数据处理的连续性和稳定性
SOUND_V = 343           # 声速
ANGLE_UNIT = 0.00001    # 角度最小单位(用于离散化)

# 图形化界面相关参数
RADIUS = 3              # 圆半径
WIDTH = 10              # 图像大小

# 每个声道相对于声道0的交叉相关结果
cor_res_lists = [[] for _ in range(USED_CHANNELS - 1)]
# 存储每个声道音频数据的列表
audio_data = [[] for _ in range(USED_CHANNELS)]
# 用于交叉相关的切割数据
cor_data = [[] for _ in range(USED_CHANNELS)] #定义三个相关列表
# 与声源的距离之差
relative_dis = np.zeros(3)
# 各声道坐标(坐标系实际是按照1号麦克风为原点，1-2号为x轴正方向，1-4号为y轴正方向建立的，但画图时还是按照上面设备图的方向作的上下左右)
M = np.array([
    [0.0457, 0],
    [0.0457, 0.0457],
    [0, 0.0457]
])
keep_theta = [0]

#####################################################################################
####################################求时延函数########################################
#####################################################################################
def tdoa():
    # 交叉相关处理
    for i in range(USED_CHANNELS-1):
        # 对其中n-1个麦克风求相对于0号麦克风早接受的时间
        for j in range(SEG_NUM):
            tmp_cor_res = np.correlate(cor_data[0][j*SEG_LEN:(j+1)*SEG_LEN],    #从第j*500个取到第（j+1）*500个采样点
                                        cor_data[i][j*SEG_LEN:(j+1)*SEG_LEN], mode='full')  # 计算两个数组的相关性，full代表覆盖所有的时间偏移 
            discrete_res = (np.argmax(tmp_cor_res) - (SEG_LEN - 1)) / RESPEAKER_RATE    # 转换互相关函数最大为实际时间差
            # discrete_res = round((np.argmax(tmp_cor_res) - (SEG_LEN - 1)) / RESPEAKER_RATE / ANGLE_UNIT) * ANGLE_UNIT
            cor_res_lists[i].append(discrete_res)
        cor_res_lists[i] = cor_res_lists[i][-REMAIN_LENGTH:]     # 确保参与投票的数量始终为10

        # 计数器，用于投票
        counter = Counter(cor_res_lists[i])   # 统计出现频率
        relative_dis[i] = counter.most_common(1)[0][0] * SOUND_V  # 即众数

        # 平均数，用于求解
        # relative_dis[i] = np.mean(cor_res_lists[i]) * SOUND_V   # 即平均数

    # TDOA的数学计算
    S = np.linalg.inv(M.T @ M) @ M.T @ relative_dis   # 使用最小二乘法求解一线性方程组
    keep_theta[0] = np.arctan2(S[1], S[0])
    return keep_theta[0]

#####################################################################################
####################################判断是否泄漏函数##################################
#####################################################################################

def judgement(audio):

    # 频域判断
    audio_data = np.frombuffer(audio, dtype=np.int16)
    # 选择窗口函数，例如汉明窗
    window = get_window('hamming', len(audio_data))
    audio_data_windowed = audio_data * window

    # 对窗口化后的数据进行FFT
    # 归一化FFT结果    
    fft_data = np.fft.fft(audio_data_windowed)  # 进行快速傅里叶变换（FFT）
    freqs = np.fft.fftfreq(len(audio_data_windowed), 1/RESPEAKER_RATE) # 获取频率轴
    fft_data_normalized = fft_data / len(audio_data_windowed)
    warning_freq_amp = np.abs(fft_data_normalized[(freqs >= 2000) & (freqs <= 5000)])
    print(max(warning_freq_amp))
    #如果警告频率范围内的振幅超过某个阈值，则宣布可能存在危险
    if np.max(warning_freq_amp) > 50:  # 阈值为200，可根据实际情况调整
        print("Warning: Dangerous frequency detected!")
        plt.figure()
        plt.plot(fft_data)
        return True
    #else:
        #print("Normal: No dangerous frequency detected.")

    # 幅值域判断
    pieces = 100  # 将音频数据分成100段
    segment_length = len(audio_data) // pieces  # 每段的长度
    # 计算每段的平均值
    segment_means = [np.mean(audio_data[i*segment_length:(i+1)*segment_length]) for i in range(pieces)]

    if max(segment_means) > 1000:  
        print("Warning: Dangerous amplitude detected!")
        return True
    else:
        print("Normal: No dangerous amplitude detected.")

    # 与环境声对比





audio = pyaudio.PyAudio()
# 打开音频流
stream = audio.open(
            rate=RESPEAKER_RATE,
            format=audio.get_format_from_width(RESPEAKER_WIDTH),
            channels=RESPEAKER_CHANNELS,
            input=True,
            input_device_index=RESPEAKER_INDEX,)



# 与环境声的相关性



#####################################################################################
####################################滤波函数##########################################
#####################################################################################

def filter(audio):






 
    return
#####################################################################################
####################################主函数###########################################
#####################################################################################
audio = pyaudio.PyAudio()

# 打开音频流
stream = audio.open(
            rate=RESPEAKER_RATE,
            format=audio.get_format_from_width(RESPEAKER_WIDTH),  # 根据width设置音频格式
            channels=RESPEAKER_CHANNELS,
            input=True,
            input_device_index=RESPEAKER_INDEX,)

# 初始化图形和点
plt.ion()  # 开启交互模式
fig, ax = plt.subplots(figsize=(5, 5))
point, = ax.plot([], [], 'o', color='gold')     # 画圆点
ax.set_xlim(0, WIDTH)
ax.set_ylim(0, WIDTH)
circle = plt.Circle((WIDTH / 2, WIDTH / 2), RADIUS, color='lightgreen', fill=False)
ax.add_artist(circle)
flag = 0  #判断是否符合的标志
x = 0; y = 0

try:
    print("Recording...")
    while True:
        # 读取音频数据
        data = stream.read(CHUNK, exception_on_overflow=False)  
        # 将数据转换为 NumPy 数组
        audio_chunk = np.frombuffer(data, dtype=np.int16)   

        # 将数据分配到各个声道
        for i in range(USED_CHANNELS):
            audio_data[i].extend(audio_chunk[i+1::RESPEAKER_CHANNELS].tolist())

        # 判断是否符合条件
        if judgement(audio_chunk):
            flag = 5  # 并判断接下来下面5段的声音信号

        # 如果已经累积了足够多段了且符合条件，则可以进行计算处理   
        if len(audio_data[0]) > SEG_LEN * SEG_NUM and flag > 0:

            # 保存原始音频文件
            np.savetxt('data.csv', audio_chunk, delimiter=',')

            # 对原始音频文件进行滤波处理并保存
            audio_filter = filter(audio_chunk)

            # 对声音泄漏定位
            for i in range(USED_CHANNELS):
                cor_data[i] = audio_data[i][0:SEG_LEN * SEG_NUM]
                audio_data[i] = audio_data[i][SEG_LEN * SEG_NUM - OVERLAP:]

            theta = tdoa() # 用时延函数求方位角
            
            # 实时更新绘图
            x = WIDTH / 2 - RADIUS * np.cos(theta - np.pi / 2)
            y = WIDTH / 2 - RADIUS * np.sin(theta - np.pi / 2)
            point.set_data(x, y)
            plt.draw()
            plt.pause(0.3)  # 暂停以便于观察
            flag = flag - 1
        else:   
            point.set_data(x,y)
            plt.draw()
            plt.pause(0.1)

        if not plt.fignum_exists(fig.number):
            print("Recording stopped.")
            break

except KeyboardInterrupt:
    print("Recording stopped.")

# 停止和关闭流
stream.stop_stream()
stream.close()
audio.terminate()

plt.ioff()  # 关闭交互模式
plt.show()  # 显示最终图形
