## 本文件为个人测试ros文件
### 注意：
	1. 机器人名暂为mrobot，后期应改为AGV
	2. 雷达融合后的激光话题名为/scan，而非/scan_multi，话题设置在laser_multi_merger.launch、laser_multi_merger.cpp（131行，默认为/scan_multi）文件中设置
	3. amcl、path_plan等运行时要求/scan话题，因此要先运行雷达融合节点：roslaunch mrobot_laser_merge  laserscan_multi_merger.launch
	4. 虚拟机在标定d435i时需要eigen3，且安装目录为：/usr/local/include/eigen3，而非雷达融合代码编译文件中包含的eigen3默认安装路径，所以若编译时报错有关eigen3问题，应修改编译文件中的eigen3安装路径。
        5. 若遇到以下提示编码出错等问题：则将/opt/ros/melodic/lib/python2.7/dist-packages/sitecustomize.py 文件的注释删除。
	   此文件为自建文件，目的为将 python2.7 环境的编码方式由 ASCII 改为 Unicode，python3 不存在此问题
		- 运行roslaunch mrobot_description gazebo_mrobot_house.launch 提示：UnicodeEncodeError: 'ascii' codec can't encode characters in position并且无法加载模型
		- 执行 git 命令，报错：Error in sitecustomize; set PYTHONVERBOSE for traceback:NameError: name 'reload' is not defined
        6. 项目中的几个.vscode文件中包含项目所在路径，clone后若出现问题要修改路径
	7. 代码 clone 到本地后可能会出现错误，如实现 path_plan 功能时在 map Frame下机器人无法正常显示；slam07 建图时只能在启动的一瞬间建立一张图，无法后续建图等错误。
		目前未找到相关原因，可以发布静态坐标转换暂时解决问题：
		<launch>
			<node pkg="tf" type="static_transform_publisher" name="map_to_odom" args="0.0 0.0 0.0 0 0 0.0 /map /odom 1000"/>
		</launch>


###  部分功能介绍：
	1. 使用Web 端进行简单的地图显示及导航点设置：
		(1)概述：
			mrobot_action：功能包为简单roslib测试功能包，主要web功能位于mrobot_Webapp
		(2)依次执行：roslaunch mrobot_description gazebo_mrobot_house.launch
			- roslaunch path_plan path_plan.launch
			- roslaunch mrobot_laser_merge laserscan_multi_merger.launch
			- roslaunch rosbridge_server rosbridge_websocket.launch
			- 浏览器打开 nav.html
			- 以及 rosrun robot_pose_publisher robot_pose_publisher
		(3)注意：
			- robot_pose_publishr功能包较简单，没有适合melodic版本的官方下载，可通过源码下载后编译https://github.com/GT-RAIL/robot_pose_publisher
			- 目前启动 robot_pose_publishr 的方式为 rosrun ，如有必要也可将其加入 launch 文件简化启动过程
			- mrobot_action/web/static文件夹下的文件可以从网上下载，但在将其导入 nav.html 时一定要使用*绝对路径*
	2. 仿真环境下的Web端手操器：
		(1)主要参考mrobot_Webapp目录下的readme.md
