#/bin/bash
cd ~

sudo dnf install -y http://download1.rpmfusion.org/free/fedora/rpmfusion-free-release-25.noarch.rpm
sudo dnf install -y python-devel python3-devel
sudo dnf install -y gcc-c++
sudo dnf install -y boost*
sudo dnf install -y SDL*
sudo dnf install -y texstudio
sudo dnf install -y git
sudo dnf install -y xrdp
sudo dnf install -y http://download.teamviewer.com/download/teamviewer.i686.rpm

#cat packages | xargs -n 1 sudo dnf install -y
sudo dnf clean all

git config --global credential.helper 'cache'
git config --global user.name 'Lis, Andrzej'
git config --global user.email 'andrzej.lis3@gmail.com'
git config --global push.default 'simple'
git config --global core.eol 'lf'
git config --global core.autocrlf 'input'
git config --global core.excludesfile '~/.gitignore'

sudo systemctl enable xrdp.service
sudo systemctl start xrdp.service
sudo systemctl enable xrdp-sesman.service
sudo systemctl start xrdp-sesman.service

sudo systemctl enable sshd.service
sudo systemctl start sshd.service

sudo sed -i 's/^#autologin-user=.*/autologin-user=andrz/' /etc/lightdm/lightdm.conf
sudo sed -i 's/^#autologin-user-timeout=.*/autologin-user-timeout=0/' /etc/lightdm/lightdm.conf
sudo sed -i 's/^#user-session=.*/user-session=mate/' /etc/lightdm/lightdm.conf

sudo hostnamectl set-hostname --static "fedora"

#system upgrade
#sudo dnf upgrade --refresh -y
#sudo dnf install dnf-plugin-system-upgrade -y
#sudo dnf system-upgrade download --refresh --releasever=25
#sudo dnf system-upgrade reboot

#list packages
#dnf list | cut -f1 -d" " | cut -f 1 -d. | sort | uniq -u > packages