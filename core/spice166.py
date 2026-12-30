from cis166 import *
extra.update(dict(pair.split('|') for pair in """Accessories|附件
Advanced|高级
Advanced Analysis|高级分析
Bias Points|偏置点
Copy|复制
Create Netlist|生成网表
Current Into Pin|流入引脚的电流
Cut|剪切
Delete All|全部删除
Edit PSpice Model|编辑 PSpice 模型
Edit PSpice Stimulus|编辑 PSpice 激励
Edit Simulation Profile|编辑仿真配置
Enable|启用
Enable Bias Current Display|显示偏置电流
Enable Bias Power Display|显示偏置功率
Enable Bias Voltage Display|显示偏置电压
Export Parameters to Optimizer|导出参数到优化器
File|文件
Group Delay of Current|电流群延时
Group Delay of Voltage|电压群延时
Hide All|全部隐藏
Imaginary Part of Current|电流虚部
Imaginary Part of Voltage|电压虚部
Import Model Parameters|导入模型参数
Import Optimizable Parameters|导入可优化参数
List|列表
Make Active|设为当前配置
Marker List|标记列表
Markers|标记
Mirror|镜像
Monte Carlo|蒙特卡洛分析
New|新建
New Simulation Profile|新建仿真配置
Optimizer|优化器
PSpice Library|PSpice 库
PSpice Model|PSpice 模型
PSpice Stimulus|PSpice 激励
Parametric Plot|参数曲线
Phase of Current|电流相位
Phase of Voltage|电压相位
Place Optimizer Parameters|放置优化参数
Plot Window Templates|波形窗口模板
Power Dissipation|功耗
Preferences|首选项
Real Part of Current|电流实部
Real Part of Voltage|电压实部
Run|运行
Run Optimizer|运行优化器
Run Smoke|运行应力分析
Sensitivity|灵敏度
Show All|全部显示
Simulate Selected Profile(s)|仿真选定配置
Smoke|应力分析
Toggle Selected Bias Current|切换所选偏置电流
Toggle Selected Bias Power|切换所选偏置功率
Toggle Selected Bias Voltage|切换所选偏置电压
View Netlist|查看网表
View Output File|查看输出文件
View Results|查看结果
View Simulation Results|查看仿真结果
Voltage Differential|差分电压
Voltage Level|电压电平
dB Magnitude of Current|电流幅度（dB）
dB Magnitude of Voltage|电压幅度（dB）""".splitlines()))
rel='tools/capture/orpiPspice.dll'
spice=target.parent/'orpiPspice.dll'
with zipfile.ZipFile(home/'package.zip') as z:
 digest=json.loads(z.read('manifest.json'))['versions']['166']['files'][rel]['zh']
if __name__=='__main__':
 for mode in ['zh','bilingual']:
  make(mode)
  make(mode,spice,digest,'spice')
