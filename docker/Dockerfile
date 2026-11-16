# ============================================================================
# Dockerfile: Práctica 2 - Proyecto Abierto de Desarrollo
# Robótica Inteligente - Universidad de Alicante (Curso 2026/2027)
# Base Image: Ubuntu 24.04 LTS Noble Numbat
# ============================================================================
FROM ubuntu:24.04

# Evitar prompts interactivos durante la instalación
ENV DEBIAN_FRONTEND=noninteractive

# ============================================================================
# 1. Configuración de Sistema, Locales y Zona Horaria
# ============================================================================
RUN apt-get update && apt-get install -y --no-install-recommends \
    locales \
    sudo \
    tzdata \
    ca-certificates \
    curl \
    gnupg2 \
    lsb-release \
    wget \
    && locale-gen en_US en_US.UTF-8 es_ES.UTF-8 \
    && update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8 \
    && rm -rf /var/lib/apt/lists/*

ENV LANG=en_US.UTF-8
ENV LC_ALL=en_US.UTF-8
ENV TZ=Europe/Madrid

# ============================================================================
# 2. Herramientas de Compilación, Depuración y Dependencias Esenciales
# ============================================================================
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    git \
    pkg-config \
    gdb \
    valgrind \
    terminator \
    tmux \
    vim \
    nano \
    tree \
    htop \
    net-tools \
    iputils-ping \
    python3-pip \
    python3-dev \
    python3-setuptools \
    python3-wheel \
    python3-flake8 \
    python3-pytest \
    python3-numpy \
    python3-scipy \
    python3-matplotlib \
    libeigen3-dev \
    libboost-all-dev \
    libpcl-dev \
    && rm -rf /var/lib/apt/lists/*

# ============================================================================
# 3. Repositorios Oficiales de ROS 2 Jazzy y Gazebo Harmonic
# ============================================================================
RUN mkdir -p /root/.gnupg && chmod 700 /root/.gnupg \
    && gpg --no-default-keyring --keyring /usr/share/keyrings/ros-archive-keyring.gpg --keyserver hkp://keyserver.ubuntu.com:80 --recv-keys F42ED6FBAB17C654 \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu noble main" | tee /etc/apt/sources.list.d/ros2.list > /dev/null \
    && gpg --no-default-keyring --keyring /usr/share/keyrings/pkgs.osrf.gpg --keyserver hkp://keyserver.ubuntu.com:80 --recv-keys 67170598AF249743 \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs.osrf.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable noble main" | tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null

# ============================================================================
# 4. Instalación de ROS 2 Jazzy, Gazebo Harmonic y Herramientas Colcon
# ============================================================================
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-desktop \
    ros-jazzy-ros-gz \
    gz-harmonic \
    python3-colcon-common-extensions \
    python3-rosdep \
    python3-vcstool \
    ros-jazzy-rviz2 \
    && rm -rf /var/lib/apt/lists/*

# ============================================================================
# 5. Pila de Navegación Nav2 y Plataforma TurtleBot 4
# ============================================================================
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-navigation2 \
    ros-jazzy-nav2-bringup \
    ros-jazzy-slam-toolbox \
    ros-jazzy-robot-localization \
    ros-jazzy-twist-mux \
    ros-jazzy-teleop-twist-keyboard \
    ros-jazzy-xacro \
    ros-jazzy-robot-state-publisher \
    ros-jazzy-joint-state-publisher \
    ros-jazzy-joint-state-publisher-gui \
    ros-jazzy-turtlebot4-simulator \
    ros-jazzy-turtlebot4-navigation \
    ros-jazzy-turtlebot4-description \
    ros-jazzy-turtlebot4-viz \
    && rm -rf /var/lib/apt/lists/*

# ============================================================================
# 6. Manipulación Robótica (UR3e + MoveIt 2), LIO y Paquetes de Optimización
# ============================================================================
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-ur \
    ros-jazzy-ur-simulation-gz \
    ros-jazzy-moveit \
    ros-jazzy-rko-lio \
    libgtsam-dev \
    libgtsam-unstable-dev \
    && rm -rf /var/lib/apt/lists/*

# Inicializar rosdep
RUN rosdep init && rosdep update

# ============================================================================
# 7. Configuración de Usuario No-Root (developer UID/GID 1000)
# ============================================================================
ARG USERNAME=developer
ARG USER_UID=1000
ARG USER_GID=$USER_UID

RUN if getent passwd ubuntu; then userdel -r ubuntu; fi \
    && groupadd --gid $USER_GID $USERNAME \
    && useradd --uid $USER_UID --gid $USER_GID -m $USERNAME \
    && echo "$USERNAME ALL=(root) NOPASSWD:ALL" > /etc/sudoers.d/$USERNAME \
    && chmod 0440 /etc/sudoers.d/$USERNAME

USER $USERNAME
WORKDIR /home/$USERNAME

# Creación de estructura de workspace de desarrollo
RUN mkdir -p /home/$USERNAME/ros2_ws/src

# Inyección de configuración de entorno en .bashrc
RUN echo "source /opt/ros/jazzy/setup.bash" >> /home/$USERNAME/.bashrc \
    && echo "export TURTLEBOT4_MODEL=standard" >> /home/$USERNAME/.bashrc \
    && echo "export GZ_VERSION=harmonic" >> /home/$USERNAME/.bashrc \
    && echo "if [ -f /home/$USERNAME/ros2_ws/install/setup.bash ]; then source /home/$USERNAME/ros2_ws/install/setup.bash; fi" >> /home/$USERNAME/.bashrc \
    && echo "export QT_X11_NO_MITSHM=1" >> /home/$USERNAME/.bashrc

WORKDIR /home/$USERNAME/ros2_ws

CMD ["bash"]
