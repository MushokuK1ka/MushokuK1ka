---
title: "用 Seafile 搭一个内网项目盘：从共享资料库到文件取回"
date: "2026-12-02"
description: "在空白 Ubuntu 主机上用 Docker Compose 搭建 Seafile，让两位同事分别用读写和只读账号交接文件，并在另一台电脑核对下载结果。"
---

假设美术和审稿两位同事要共用一个「交付资料」库。美术可以替换封面，审稿的人只需要取走定稿。两人都从浏览器进库。这种工作用文件共享就能完成，项目因此选了 Seafile 社区版，把文档在线协作留给有实际需求时再加。

准备一台有固定内网 IPv4 地址、可以联网拉取镜像的 Ubuntu Server 24.04 主机，以及同一局域网内的一台 Windows 电脑。给实验机分配 4 核、4 GB 内存，磁盘除了放交付文件，还要给历史版本和备份留出空间。本文在一台空主机上使用 443 端口和 Docker Compose。示例站名是 `files.example.test`。团队网段、服务器地址和密码由读者填写。[Seafile 硬件要求](https://manual.seafile.com/13.0/setup/system_requirements/)

<figure class="workflow-map">
<a href="/images/project-guides/seafile-project-library.svg" aria-label="打开内网项目盘架构图原图"><img src="/images/project-guides/seafile-project-library.svg" width="520" height="868" loading="lazy" decoding="async" alt="浏览器向内网 DNS 查询服务器地址，随后通过 HTTPS 连接 Caddy。Caddy 检查来源网段，Seafile 再按资料库权限决定能否读写。下方标出了数据库、文件和证书各自的备份位置。"></a>
<figcaption>浏览器查到服务器地址后，直接连接 Caddy。Caddy 检查来源网段，Seafile 检查资料库权限。图下方列出了恢复文件和这些权限时需要保留的目录。</figcaption>
</figure>

## 在空主机上装 Docker

以下 Linux 命令在服务器的 Bash 中运行。下面第一行切换到管理员终端。如果已经装好 Docker，只需在管理员终端执行最后两条命令。能列出容器并打印 Compose 版本，就可以准备资料库。[Docker 官方 Ubuntu 安装说明](https://docs.docker.com/engine/install/ubuntu/)

```bash
sudo -i
apt-get update
apt-get install -y ca-certificates curl openssl
install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod 0644 /etc/apt/keyrings/docker.asc
cat > /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: noble
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
systemctl enable --now docker
docker ps
docker compose version
```

运行 `ip -br -4 addr` 找到服务器的内网 IPv4，再用 `ip -4 route` 查看该网卡的网段。记下这两个值。地址用作入口的监听地址，网段用来决定哪些客户端能进入。如果团队隔着路由器，填写客户端实际所在、且按约定允许访问的网段。用 `ss -ltn 'sport = :443'` 查看端口，空主机应当没有监听记录。

## 写下资料库的地址、密码和存储位置

在内网 DNS 增加一条 A 记录，把 `files.example.test` 指向服务器的内网 IPv4。只在一台 Windows 电脑上试用时，也可以用管理员权限编辑 `C:\Windows\System32\drivers\etc\hosts`，在新的一行填写「服务器实际 IPv4、一个空格、files.example.test」。在这台电脑运行 `ping -4 files.example.test`，核对首行显示的地址。这一步只检查主机名解析，网盘随后再启动。

回到服务器。以下步骤使用一个全新的 `/opt/seafile-lab` 目录。从官方 13.0 手册下载应用模板，自己写一个较短的 `.env`。Seafile 会读取它生成初始数据库与应用配置。随机密码只生成一次，后续维护沿用原文件。[官方 Compose 模板](https://manual.seafile.com/13.0/repo/docker/ce/seafile-server.yml) · [13.0 环境变量说明](https://manual.seafile.com/13.0/config/env/)

```bash
mkdir -m 0700 /opt/seafile-lab
cd /opt/seafile-lab
umask 077
curl -fsSLo seafile-server.yml https://manual.seafile.com/13.0/repo/docker/ce/seafile-server.yml
read -rp '服务器内网 IPv4：' lan_ip
read -rp '允许访问的客户端 IPv4 网段（CIDR）：' lan_cidr
# 仅首次建站时生成密码。后续启动沿用同一份 .env。
cat > .env <<EOF
COMPOSE_FILE=seafile-server.yml,lan.yml
COMPOSE_PATH_SEPARATOR=,
SEAFILE_SERVER_HOSTNAME=files.example.test
SEAFILE_SERVER_PROTOCOL=https
TIME_ZONE=Asia/Shanghai
LAN_IP=$lan_ip
LAN_CIDR=$lan_cidr
SEAFILE_VOLUME=./state/files
SEAFILE_MYSQL_VOLUME=./state/mysql
INIT_SEAFILE_MYSQL_ROOT_PASSWORD=$(openssl rand -hex 24)
SEAFILE_MYSQL_DB_PASSWORD=$(openssl rand -hex 24)
INIT_SEAFILE_ADMIN_EMAIL=owner@example.test
INIT_SEAFILE_ADMIN_PASSWORD=$(openssl rand -hex 18)
JWT_PRIVATE_KEY=$(openssl rand -hex 32)
CACHE_PROVIDER=redis
REDIS_PASSWORD=$(openssl rand -hex 24)
ENABLE_SEADOC=false
EOF
```

`owner@example.test` 是练习用的管理员登录名，可以在首次启动前换成自己的邮箱。数据库管理员、应用数据库账号和网页管理员分别使用不同的密码。用 `less .env` 在服务器上查看首次登录密码并保存到密码管理器。日后修改网页账号密码请用账号管理功能。改写 `INIT_` 开头的变量不会重置已有账号。

## 让内网电脑通过 HTTPS 进入

官方应用模板提供 `seafile`、`db`、`redis` 三个服务。下面在同一个 Docker 网络增加普通 Caddy，代替官方默认的代理组件。普通 Caddy 从文件读规则，直接按服务名访问 `seafile:80`，无需挂载 Docker socket。两个配置文件和 `.env` 放在同一目录。[Seafile 的反向代理接口](https://manual.seafile.com/13.0/setup/use_other_reverse_proxy/) · [Caddy 本地证书](https://caddyserver.com/docs/caddyfile/directives/tls#internal)

新建 `lan.yml`。

```yaml
services:
  gateway:
    image: caddy:2-alpine
    restart: unless-stopped
    # 只在指定的内网地址监听 HTTPS。
    ports:
      - "${LAN_IP:?请填写服务器内网地址}:443:443/tcp"
    environment:
      LAN_HOST: ${SEAFILE_SERVER_HOSTNAME}
      LAN_CIDR: ${LAN_CIDR:?请填写客户端网段}
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile:ro
      - ./state/caddy:/data
    networks:
      - seafile-net
```

同目录新建 `Caddyfile`。客户端直接连接这台 Linux 主机。Caddy 取实际 TCP 对端地址与 `LAN_CIDR` 比较，匹配才转发，其余请求返回 403。这里使用本地 CA 发证书，外网域名和公网端口转发都用不上。

```caddyfile
{
    auto_https disable_redirects
}

{$LAN_HOST} {
    tls internal
    @team remote_ip {$LAN_CIDR}
    # 允许网段的请求交给 Seafile，再由它检查账号权限。
    handle @team {
        reverse_proxy seafile:80
    }
    handle {
        respond 403
    }
}
```

启动前，先让 Compose 合并两个文件。`config --quiet` 成功时没有输出。`config --services` 应列出 `db`、`redis`、`seafile`、`gateway`，顺序可能不同。直接打印完整配置会同时打印已经展开的密码。

```bash
docker compose config --quiet
docker compose config --services
docker compose pull
docker compose up -d
docker compose ps
docker compose logs --tail=60 gateway seafile
```

初次启动要等数据库建表。等 `seafile` 变为 `healthy`，再到客户端访问。只有 `gateway` 的 443 应发布在宿主机指定的内网地址上。`docker compose ps` 中其他服务出现孤立的 `80/tcp` 或 `3306/tcp`，只是容器端口说明。公开到宿主机的映射才会有 `->`。

## 在客户端信任证书，再分配读写权限

Caddy 生成的根证书保存在 `state/caddy`。从服务器导出根证书的**公钥证书文件**，记录它的 SHA-256。在已经信任的文件传输通道中把这一个 `.crt` 交给测试电脑。带私钥的整个 Caddy 数据目录由服务器保管。

```bash
# 只把根证书交给客户端，签发证书的私钥留在服务器上。
docker compose cp gateway:/data/caddy/pki/authorities/local/root.crt ./seafile-lab-root.crt
sha256sum seafile-lab-root.crt
```

在 Windows 的证书文件所在目录运行下面两条 PowerShell 命令。先对照两端的摘要，相同后再执行第二条，将证书加入当前用户的受信任根。仅在受管理的测试电脑上信任这个项目的 CA。使用其他系统的成员请将同一证书导入浏览器或客户端实际使用的信任库。

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '.\seafile-lab-root.crt'
certutil.exe -user -addstore Root .\seafile-lab-root.crt
```

用 Edge 打开 `https://files.example.test`。地址栏使用申请证书时的主机名。用 `.env` 里的管理员账号登录后，可以按下面的次序走一遍交接。

1. 在「系统管理 → 用户」创建两位普通用户，一位用于上传、一位用于审稿，分别设置密码。在群组管理中建立「制作组」和「审稿组」，将两位用户分别加入对应的组。
2. 由资料库所有者在「我的资料库」新建「交付资料」，打开该库的「共享」。将库以**读写**权限共享给制作组，以**只读**权限共享给审稿组。练习时由管理员兼任所有者即可。
3. 用两个浏览器配置文件分别登录两位普通用户。制作成员在共享库中新建文件夹并上传 ZIP。审稿成员应能打开该文件夹并下载 ZIP，写入或替换文件的操作应不可用。管理员界面能上传，只能说明管理员有权限，用普通账号才能看出分组设置是否正确。

## 检查一次真正的交付

项目实际部署时，从另一台内网电脑上传了一份 **32 MiB、带中文文件名的 ZIP**，再从共享库下载，上传前和下载后的 SHA-256 一致。从允许网段之外发起的请求返回 403。这里的 32 MiB 是本次样本大小，不能据此推算服务器的吞吐量或单文件上限。

自己复做时，把原文件和下载文件放在不同的目录。这样下载时即使文件名相同，也不会误拿同一份本地文件计算两遍。将下面的路径换成实际路径。

```powershell
$before = (Get-FileHash -LiteralPath '.\上传前\交付样例.zip' -Algorithm SHA256).Hash
$after  = (Get-FileHash -LiteralPath '.\下载后\交付样例.zip' -Algorithm SHA256).Hash
$before -eq $after
```

结果应为 `True`。再请制作成员更新一份小文本，用审稿账号重新下载，确认文件已换成新版。如果资料库启用了历史保留，还可以在历史记录中找到旧版，试着下载它。读写权限、文件内容和版本历史是三次不同的观察，一次哈希相等只能回答其中一个问题。

| 在哪一步停住 | 先看什么 |
| --- | --- |
| 浏览器连不到服务器 | 客户端执行 `Test-NetConnection files.example.test -Port 443`，对照解析出的地址、允许的网段和 `docker compose ps` 里的监听地址。 |
| 提示证书不可信 | 核对浏览器地址栏的主机名，以及当前用户信任库中的根证书。重新创建 Caddy 数据卷可能会生成另一套 CA。 |
| 得到 403 或 502 | 403 时先查客户端实际出口地址与 `LAN_CIDR`，尤其注意 VPN 或中间代理。502 时查 `docker compose ps` 和 `docker compose logs --tail=80 seafile db`，确认应用已经完成建表并开始服务。 |
| 进得去，却不能上传 | 确认当前浏览器登录的是制作成员，目标是共享给制作组的资料库，授予的是读写权限。 |

## 备份要带走什么

资料库中的 `交付资料/封面.png` 是网页里能识别的路径。服务端用目录对象记录名字，用文件对象引用数据块，历史版本再指向当时的目录树。只拷贝存放数据块的目录，无法同时带走账号和共享关系。[Seafile 存储模型](https://manual.seafile.com/13.0/develop/data_model/) · [官方备份与恢复手册](https://manual.seafile.com/13.0/administration/backup_recovery/)

本教程把 MariaDB、应用数据、Caddy 的证书及私钥都挂载到了项目目录的 `state/` 下。小团队能安排短暂停机时，可以在无上传任务的时间窗口做一次整目录冷备份。执行前确认备份盘空间足够。这里把归档先写到本机，随后把它复制到有访问控制的另一块磁盘。只有这一份本机归档时，主机磁盘故障仍会同时损坏服务和备份。

```bash
cd /opt/seafile-lab
(
  set -e
  umask 077
  install -d -m 0700 /var/backups/seafile-lab
  backup="/var/backups/seafile-lab/$(date +%Y%m%d-%H%M%S).tar.gz"
  # 停止写入后再一起归档文件和数据库。退出子终端时重新启动服务。
  trap 'docker compose start' EXIT
  docker compose stop -t 120
  tar -C /opt -czf "$backup" seafile-lab
  tar -tzf "$backup" > /dev/null
)
docker compose ps
```

归档中有账号凭据和 CA 私钥，需要限制读取权限。恢复演练选一台隔离的服务器，使用与备份时相同的镜像版本，从空目录恢复 `.env`、两份 Compose 配置、`Caddyfile` 和 `state/`。把测试电脑的域名指向恢复机，在 `.env` 里调整监听地址和允许网段。重新启动后，用审稿账号取回同一份 ZIP，再比较摘要，才能确认文件、权限和证书一起恢复了。
