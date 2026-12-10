#!/bin/sh
# Runs at the end of the Debian install; /target is the new system.
H=/target/home/george/.ssh
mkdir -p $H && cp /cdrom/chromebook/authorized_keys $H/authorized_keys
chmod 700 $H && chmod 600 $H/authorized_keys
in-target chown -R george:george /home/george/.ssh
# Keep running with the lid closed
mkdir -p /target/etc/systemd/logind.conf.d
printf '[Login]\nHandleLidSwitch=ignore\nHandleLidSwitchExternalPower=ignore\nHandleLidSwitchDocked=ignore\n' > /target/etc/systemd/logind.conf.d/lid.conf
in-target systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target
