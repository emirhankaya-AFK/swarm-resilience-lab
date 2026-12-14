#!/usr/bin/env bash
set -euo pipefail
# Bootstrap the same recorded official ROS apt-source version.
version=1.3.0
curl --fail --location --retry 3 -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${version}/ros2-apt-source_${version}.noble_all.deb"
sudo dpkg -i /tmp/ros2-apt-source.deb
sudo add-apt-repository -y universe
bash dependencies/install-locked-apt.sh dependencies/ros-noble-amd64.lock
set +u
source /opt/ros/jazzy/setup.bash
set -u
[[ "$ROS_DISTRO" == jazzy ]]
gz sim --versions | tee /tmp/swarm-gz-version.log
grep -Eq '(^|[^0-9])8\.15\.0([^0-9]|$)' /tmp/swarm-gz-version.log
printf 'LOCKED_ROS=PASS Jazzy Harmonic 8.15.0\n'
