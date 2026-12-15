#!/usr/bin/env bash
set -eo pipefail

# The official image already creates MYSQL_DATABASE. Skip the standalone script's
# default database statements and apply the same tables to that selected database.
sed '/^CREATE DATABASE IF NOT EXISTS `talent_pulse` /d; /^USE `talent_pulse`;/d' /opt/talentpulse/init.sql |
    MYSQL_PWD="${MYSQL_ROOT_PASSWORD:?}" mysql --protocol=socket --user=root --database="${MYSQL_DATABASE:?}"
