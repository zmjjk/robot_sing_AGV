% ============================================================
% MATLAB 轨迹导出模板
% 把你的轨迹变量替换下面的示例变量名即可
% ============================================================

% 假设你的轨迹变量：
%   t_vec     : 时间列向量 [N x 1]，单位秒
%   x_vec     : x 坐标    [N x 1]，单位米
%   y_vec     : y 坐标    [N x 1]，单位米
%   theta_vec : 偏航角    [N x 1]，单位弧度

% ── 替换为你的实际变量名 ──────────────────────────────────
% t_vec     = your_time_variable;
% x_vec     = your_x_variable;
% y_vec     = your_y_variable;
% theta_vec = your_theta_variable;
% ─────────────────────────────────────────────────────────

% 注意：地图原点为 (-50, -50)，分辨率 0.05m
% 如果你的 MATLAB 坐标是栅格索引，需要转换：
%   x_meter = x_grid * 0.05 + (-50);
%   y_meter = y_grid * 0.05 + (-50);

% 组合并导出
traj = [t_vec, x_vec, y_vec, theta_vec];

output_path = '/home/guoxuan/singel_AGV/singel_mrobot/catkin/src/agv_traj_executor/data/trajectory.csv';
writematrix(traj, output_path);
fprintf('轨迹已导出到: %s\n', output_path);
fprintf('共 %d 个采样点，时间跨度 %.2f 秒\n', size(traj,1), t_vec(end)-t_vec(1));
