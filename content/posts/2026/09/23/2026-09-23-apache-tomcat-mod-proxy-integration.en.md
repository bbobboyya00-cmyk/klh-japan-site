---
title: "Routing /app/ to Tomcat while Apache serves static files"
slug: "apache-tomcat-mod-proxy-integration"
date: 2026-09-23T10:20:39+09:00
draft: false
lastmod: 2026-12-19T06:00:00+09:00
image: ""
description: "Compare direct and proxied requests to isolate context-path errors and redirects to the internal listener."
categories: ["Linux System Admin"]
tags: ["apache-httpd", "apache-tomcat", "mod-proxy", "reverse-proxy", "systemd"]
author: "K-Life Hack"
---

Consider a server where Apache owns the home page and Tomcat owns /app/. Compare the same application URL on each listener to locate a failed mapping.

This article explains the steps to build an integration infrastructure that deploys Apache HTTP Server (hereinafter referred to as Apache) as a front-end Web server and reverse proxy, and forwards dynamic requests to Apache Tomcat (hereinafter referred to as Tomcat), which is the back-end Web application server (WAS). For the integration module, we adopt <code>mod_proxy_http</code>, which has a simpler configuration and more easily maintains standard HTTP/1.1 semantics compared to the binary protocol AJP (mod_jk).



## System Topology and Verification Environment

This configuration assumes a colocation model where Apache and Tomcat coexist on the same host. When expanding to a multi-node configuration, change the proxy forwarding destination address to the IP address of the target WAS as appropriate.



* <b>OS</b>: Ubuntu 24.04 LTS
* <b>Front-end</b>: Apache HTTP Server (Port 80)
* <b>Back-end</b>: Apache Tomcat 10.1.59 (Port 8080 / localhost)

---

## Installation and Initial Configuration of Apache HTTP Server

First, install Apache, which will act as the reverse proxy, and the utility packages used for load testing and other purposes.



```bash
# Update the package index
sudo apt update

# Install Apache2 and utility tools
sudo apt install apache2 apache2-utils -y

# Enable and start the service
sudo systemctl enable --now apache2
```

After the installation is complete, verify that Apache is successfully listening on port 80 using a browser or the <code>curl</code> command.



---

## Installation and Service Configuration of Apache Tomcat

Tomcat 10 requires Java 11 or higher as its runtime environment. To ensure security, we will create a non-privileged system user dedicated to Tomcat before deploying the binaries.



### 1. Installing Java Runtime Environment (JDK)

```bash
sudo apt install openjdk-11-jdk -y
```

### 2. Creating the System User and Directory

Create a system account without shell login privileges to isolate the process execution privileges.



```bash
# Create the installation directory
sudo mkdir -p /opt/tomcat

# Create the tomcat user with a disabled login shell
sudo useradd -r -s /bin/false -d /opt/tomcat tomcat
```

### 3. Downloading Binaries and Configuring Permissions

```bash
cd /tmp
wget https://dlcdn.apache.org/tomcat/tomcat-10/v10.1.59/bin/apache-tomcat-10.1.59.tar.gz

# Extract the archive, removing the top-level directory wrapper
sudo tar xzvf apache-tomcat-10.1.59.tar.gz -C /opt/tomcat --strip-components=1

# Change ownership to the tomcat user
sudo chown -R tomcat:tomcat /opt/tomcat
sudo chmod +x /opt/tomcat/bin/*.sh
```

### 4. Defining the systemd Service Unit

To place the Tomcat lifecycle under the service management of the OS, create <code>/etc/systemd/system/tomcat.service</code>.



```ini
[Unit]
Description=Tomcat 10 servlet container
After=network.target

[Service]
Type=forking
User=tomcat
Group=tomcat
Environment="JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64"
Environment="CATALINA_HOME=/opt/tomcat"
Environment="CATALINA_BASE=/opt/tomcat"
ExecStart=/opt/tomcat/bin/startup.sh
ExecStop=/opt/tomcat/bin/shutdown.sh

[Install]
WantedBy=multi-user.target
```

Specifying <code>Type=forking</code> here is extremely critical. The Tomcat startup script (<code>startup.sh</code>) internally forks the Java process to run in the background. If <code>Type=simple</code> is specified, systemd will misinterpret the termination of the startup script as the service stopping and will force-terminate the process.



```bash
# Reload systemd configuration and start the service
sudo systemctl daemon-reload
sudo systemctl enable --now tomcat
```

---

## Creating a JSP Artifact for Verification

To verify dynamic script execution via the proxy, place a JSP file that outputs the system time in the Tomcat document root.



```bash
sudo nano /opt/tomcat/webapps/ROOT/test.jsp

```

```jsp

&lt;%@ page contentType="text/html; charset=UTF-8" %&gt;
&lt;%@ page import="java.util.Date" %&gt;
<html>
<head><title>Integration Test</title></head>
<body>
<h1>Apache &amp; Tomcat Integration Test</h1>
<h3>Current Time: &lt;%= new Date() %&gt;</h3>
Request URI: &lt;%= request.getRequestURI() %&gt;


</body>
</html>

```

---

## Choose the proxy boundary

If Apache owns the static files and Tomcat serves only /app/, keep the mapping narrow. This example assumes the application is deployed at the same path in Tomcat and both processes share a host.

```apache
ProxyRequests Off
ProxyPass        "/app/" "http://127.0.0.1:8080/app/"
ProxyPassReverse "/app/" "http://127.0.0.1:8080/app/"
```

Enable the proxy and HTTP proxy modules before testing. A root mapping would also send static requests upstream. Keep the trailing slash consistent on both sides.

## Trace one request through both servers

```sh
apachectl configtest
curl -si http://127.0.0.1:8080/app/ | head
curl -si http://127.0.0.1/app/ | head
```

Use the configured virtual host for the second request. If the backend returns 404, check the context path and deployment first. A successful backend response paired with a proxy error calls for checking the selected virtual host, the Apache error log and local access controls. A redirect exposing the internal port calls for inspecting the Location header and the reverse mapping.

Remove the test page before making the application public. During a rolling change, drain one backend and verify active requests finish before stopping it.

[Apache mod_proxy](https://httpd.apache.org/docs/2.4/mod/mod_proxy.html)
