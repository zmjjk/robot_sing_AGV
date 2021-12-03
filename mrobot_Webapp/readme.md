# 采用的后台模板：AdminLTE —— 一个基于 bootstrap 的轻量级后台模板
## 启动 Flask 内置的开发服务器：
	（1）启动：(venv) $ flask run  # 服务器默认会监听http://127.0.0.1:5000/ 地址
	（2）使服务器外部可见（将主机地址设为0.0.0.0，此时局域网其他用户可通过http://xxx.xxx.xxx.xxx:5000 访问服务器，其中xxx为本机地址）：
			(venv) $ flask run --host=0.0.0.0  # 
	（3）更改服务器端口：(venv) $ flask run --port=8000  # 默认监听5000
	（4）更改(开发/生产)环境，默认为production(生产)：(venv) $ export FLASK_ENV=development  # 同时激活调试器(debugger)和重载器(reloader)
	（5）进入Python交互：
			(venv) $ flask shell
			>>>
	（6）查看程序中定义的所有路由关系：(venv) $ flask routes 
## 相关网页：
        （1）官网：https://adminlte.io/
        （2）各版本展示网站：http://adminlte.la998.com/v2/index.html
        （3）v3.1.0(RosSystem中使用的是v2版本)资源：https://github.com/ColorlibHQ/AdminLTE/releases/tag/v3.1.0
        （4）相关介绍：https://www.cnblogs.com/fatty-yu/p/7477694.html
## 学习记录：
        （1）侧边导航栏项目：<li class="nav-header">LABELS</li>、 <li class="nav-item">
        （2）RosSystem目录下的index_iframe.html文件中的本地搜索菜单脚本中，链接每个ifram网页的方式为url，
                        其对应值为相应界面的视图函数的app.route()装饰器中的url，而非视图函数名。
        （3）若在网页中使用了a标签链接相应页面，并要通过flask渲染后打开该网页，应使用url_for()函数设置a标签的href（注意url_for的参数为视图函数名，而非装饰器中的url），否则只能采用本地直接打开网页的方式打开链接，无法通过flask渲染后打开链接。
                        
## 注意事项：
        （1）遇到已修改代码浏览器中依然报错的某些情况，可以清除浏览器缓存再测试。
        （2）AdminLTE源文件的目录体系与flask的模板渲染要求体系差异较大，若想正常运行网页，应作如下修改：
                        ①AdminLTE-3.1.0目录下的 dist 对应 flask 模板渲染时的 static
                        ②flask渲染时要求的目录体系为：
                                ./根目录
                                        |-----templates
                                        |-----static（注意要将AdminLTE源文件下的 dist 放到与 templates 同级的根目录下并改名为 static）
                                                        |-----css
                                                        |-----img
                                                        |-----js
                                                        |-----plugins（注意要将AdminLTE源文件下的 plugins 放到改名后的 static目录下）
                        ③根据以上体系，在相应html文件中修改路径（相对路径即可）
        （3）如何将AdminLTE-3.1.0目录下的页面中的iframe去除（打开浏览器后台通过将鼠标悬浮在相应代码上查找相应元素）：
                        以404.html文件为例，非iframe部分对应：
                                <div class="content-wrapper">
                                        <div class="content-wrapper" >
                                        <!-- Content Header (Page header) -->
                                        <section>
                                        ......只需 $$ 保留 $$ 此处的两个<section>标签...
                                        </section>
                                        <!-- Main content -->
                                        <section>
                                        ......只需 $$ 保留 $$ 此处的两个<section>标签...
                                        </section>
                                        <!-- /.content -->
                                        </div>                                
                                </div>
                        iframe部分对应body标签中的
                                1.  <!-- Navbar -->
                                         ......中间部分......
                                        <!-- /.navbar -->
                                2. <!-- Main Sidebar Container -->
                                        ......中间部分......
                                        <!-- Content Wrapper. Contains page content -->
                                3. <footer></footer>标签
                                4. <!-- Control Sidebar -->
                                        <!-- /.control-sidebar -->
        （4）RosSystem为何使用ifram？
                        RosSystem使用iframe可以实现在多个ROS—web交互页面中仅创建一个rosbridge client的目的：
                        仅在app_iframe.js中创建了名为"ros"的ROS节点并指定了rosbridge_websocket的端口和IP，由于加载该脚本的index_iframe.html页面登录后便加载，因此也同时首先创建了ros节点。
                                                var ros = new ROSLIB.Ros({
                                                        url: 'ws://localhost:9090'
                                                });
                        而在map等其他界面中则省去了上面创建ros节点的步骤，而直接调用已经创建的该节点。
        （5）本仿真中采用的方式：创建多个rosbridge client的方法——将var 后的节点名设置为不同以区分不同的节点（即client），但此时应注意在调用相应client的地方使用正确的节点名，如将节点名设置为ros_simple，下面调用节点的地方都应修改：
                                ros_simple.on('connection', function() {
                                        console.log('Connected to websocket server.');
                                });
                                ros_simple.on('error', function(error) {
                                        console.log('Error connecting to websocket server: ', error);
                                });
                                ros_simple.on('close', function() {
                                        console.log('Connection to websocket server closed.');
                                });
                                var mycmdVel = new ROSLIB.Topic({
                                        ros : ros_simple,
                                        name : '/mycmd_vel',
                                        messageType : 'geometry_msgs/Twist'
                                });
        （6）若浏览器中demo.js文件报错：Uncaught TypeError: Cannot read properties of undefined (reading 'classList')，可以将文件更换为RosSystem中的demo.js
        （7）注意导入js文件的顺序有先后要求