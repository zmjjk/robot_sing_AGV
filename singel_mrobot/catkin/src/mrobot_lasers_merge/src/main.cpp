#include <ros/ros.h>
#include <string.h>
#include <tf/transform_listener.h>
#include <pcl_ros/transforms.h>
#include <laser_geometry/laser_geometry.h>
#include <pcl/conversions.h>
#include <pcl/point_cloud.h>
#include <pcl/point_types.h>
#include <pcl/io/pcd_io.h>
#include <sensor_msgs/PointCloud.h>
#include "laserscan_multi_merger.h"

int main(int argc, char** argv)
{
	ros::init(argc, argv, "laser_multi_merger");

    CLaserscanMerger laserMerger;

    dynamic_reconfigure::Server<laserscan_multi_mergerConfig> server;
    dynamic_reconfigure::Server<laserscan_multi_mergerConfig>::CallbackType f;

    f = boost::bind(&CLaserscanMerger::reconfigureCallback, &laserMerger, _1, _2);
	server.setCallback(f);

	ros::spin();

	return 0;
}