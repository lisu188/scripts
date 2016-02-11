#/bin/bash
cd ~

sudo dnf install http://download1.rpmfusion.org/free/fedora/rpmfusion-free-release-23.noarch.rpm

sudo dnf install python-devel python3-devel

sudo dnf install gcc-c++
sudo dnf install boost*
sudo dnf install SDL*

sudo dnf install texstudio

sudo dnf install git

git config --global credential.helper 'cache'
git config --global user.name 'Lis, Andrzej'
git config --global user.email 'andrzej.lis3@gmail.com'
git config --global push.default 'simple'
git config --global core.eol 'lf'
git config --global core.autocrlf 'input'
git congif --global core.excludesfile '~/.gitignore'

sudo dnf install xrdp
sudo systemctl enable xrdp.service
sudo systemctl start xrdp.service
sudo systemctl enable xrdp-sesman.service
sudo systemctl start xrdp-sesman.service

sudo systemctl enable sshd.service
sudo systemctl start sshd.service

sudo dnf install http://download.teamviewer.com/download/teamviewer.i686.rpm
