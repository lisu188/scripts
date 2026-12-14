import os
import re
import sys
from argparse import ArgumentParser
from json import loads
from pathlib import Path
from subprocess import check_call


class AttrDict:
    def __init__(self, values):
        self.__dict__ = values


parser = ArgumentParser()
config_path = Path(
    os.environ.get(
        "BUILD_AIRCREWS_CONFIG",
        Path(__file__).with_name("build_aircrews.local.json"),
    )
).expanduser()

if not config_path.is_file():
    parser.error(
        f"Configuration file not found: {config_path}. "
        "Copy build_aircrews.example.json to build_aircrews.local.json and configure it."
    )

CONFIG = AttrDict(loads(config_path.read_text(encoding="utf-8")))

for key, value in list(CONFIG.__dict__.items()):
    if isinstance(value, str):
        expanded = os.path.expandvars(os.path.expanduser(value))
        unresolved = re.findall(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}", expanded)
        if unresolved:
            parser.error(f"Set the environment variable(s): {', '.join(sorted(set(unresolved)))}")
        CONFIG.__dict__[key] = expanded


def get_list_type(values):
    return type(values[0]) if values else str


for key, value in CONFIG.__dict__.items():
    if isinstance(value, list):
        parser.add_argument("--" + key, nargs="+", type=get_list_type(value))
    else:
        parser.add_argument("--" + key, type=type(value))


for key, value in parser.parse_args(sys.argv[1:]).__dict__.items():
    if value is not None:
        CONFIG.__dict__[key] = value


def get_jvm_opt(key, value):
    return "-D" + key + "=" + str(value)


def get_opt(key, value=None, pref="-"):
    if value is not None and value != "":
        return [pref + key, str(value)]
    return [pref + key] if value == "" else []


def get_cp(*args):
    return os.pathsep.join(args)


CLASSWORLDS_JAR = os.path.join(CONFIG.intellij, "plugins", "maven", "lib", "maven3", "boot", "plexus-classworlds-2.4.jar")
INTELLIJ_RUNTIME_JAR = os.path.join(CONFIG.intellij, "lib", "idea_rt.jar")

MAVEN_HOME = os.path.join(CONFIG.intellij, "plugins", "maven", "lib", "maven3")
CLASSWORLDS_CONF = os.path.join(CONFIG.intellij, "plugins", "maven", "lib", "maven3", "bin", "m2.conf")
INTELLIJ_LAUNCHER = os.path.join(CONFIG.intellij, "bin")

MAVEN_HOME_OPT = get_jvm_opt("maven.home", MAVEN_HOME)
CLASSWORLDS_CONF_OPT = get_jvm_opt("classworlds.conf", CLASSWORLDS_CONF)

LIBCLASSES = os.path.join(CONFIG.runtree, "lib", "classes")
BINCLASSES = os.path.join(CONFIG.runtree, "bin", "classes")
SCRIPTS = os.path.join(CONFIG.runtree, "scripts")
LIBEXTCLASSES = os.path.join(CONFIG.runtree, "lib", "ext", "classes")

BIN_CLASSES_OPT = get_jvm_opt("env.BINCLASS", BINCLASSES)
LIB_CLASSES_OPT = get_jvm_opt("env.LIBCLASS", LIBCLASSES)
LIB_EXT_CLASSES_OPT = get_jvm_opt("env.JAVA_COMMON_LIB_DIR", LIBEXTCLASSES)
SCRIPTS_OPT = get_jvm_opt("env.SCRIPTS", SCRIPTS)

INTELLIJ_LAUNCHER_OPT = get_jvm_opt("idea.launcher.bin.path", INTELLIJ_LAUNCHER)
INTELLIJ_LAUNCHER_PORT_OPT = get_jvm_opt("idea.launcher.port", CONFIG.intellij_launcher_port)

ENCODING_OPT = get_jvm_opt("file.encoding", CONFIG.encoding)
IDEA_VERSION_OPT = get_jvm_opt("idea.version", "15.0.2")
MAVEN_REPO_LOCAL_OPT = get_jvm_opt("maven.repo.local", CONFIG.maven_repo)
ENV_CLIENT_OPT = get_jvm_opt("env.CLIENT", "ZZ")

FAIL_FAST = get_opt("fail-fast", pref="--")
MVN_SETTING = get_opt("s", CONFIG.mvn_settings_path)
THREADS = get_opt("T", CONFIG.threads)
PROFILES_OPT = get_opt("P", ",".join(CONFIG.profiles))
CLASSPATH_OPT = get_opt("classpath", get_cp(CLASSWORLDS_JAR, INTELLIJ_RUNTIME_JAR))

MAIN_CLASS = "com.intellij.rt.execution.application.AppMain"
CLASSWORLDS_MAIN_CLASS = "org.codehaus.classworlds.Launcher"


class ArgumentBuilder:
    def __init__(self):
        self._args = []

    def __iter__(self):
        return iter(self._args)

    def add_arg(self, *values):
        for value in values:
            self._add_arg(value)
        return self

    def _add_arg(self, value):
        if isinstance(value, str):
            self._args.append(value)
        else:
            self.add_arg(*value)


ARGS = ArgumentBuilder().add_arg(CONFIG.java_bin, CONFIG.heap_space, CONFIG.perm_size) \
    .add_arg(MAVEN_HOME_OPT, CLASSWORLDS_CONF_OPT, INTELLIJ_LAUNCHER_PORT_OPT) \
    .add_arg(INTELLIJ_LAUNCHER_OPT, ENCODING_OPT, CLASSPATH_OPT) \
    .add_arg(MAIN_CLASS, CLASSWORLDS_MAIN_CLASS, IDEA_VERSION_OPT) \
    .add_arg(FAIL_FAST, MVN_SETTING, MAVEN_REPO_LOCAL_OPT) \
    .add_arg(BIN_CLASSES_OPT, LIB_CLASSES_OPT, LIB_EXT_CLASSES_OPT) \
    .add_arg(SCRIPTS_OPT, ENV_CLIENT_OPT, THREADS) \
    .add_arg(CONFIG.goals, PROFILES_OPT)

check_call(list(ARGS), cwd=CONFIG.source_location)
