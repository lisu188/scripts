import sys
from argparse import ArgumentParser
from json import loads
from os import path
from subprocess import check_call


class AttrDict():
    def __init__(self, dct):
        self.__dict__ = dct


parser = ArgumentParser()


def get_list_type(lst):
    for x in lst:
        return type(x)


CONFIG = AttrDict(loads(open(path.join(path.dirname(path.realpath(__file__)), "build_aircrews.json")).read()))

for k, v in CONFIG.__dict__.items():
    if isinstance(v, list):
        parser.add_argument('--' + k, nargs="+", type=get_list_type(v))
    else:
        parser.add_argument('--' + k, type=type(v))

for k, v in parser.parse_args(sys.argv[1:]).__dict__.items():
    if v:
        CONFIG.__dict__[k] = v


def get_jvm_opt(key, value):
    return '-D' + key + '=' + str(value)


def get_opt(key, value=None, pref='-'):
    if value:
        return [pref + key, str(value)]
    return [pref + key]


def get_cp(*args):
    return path.pathsep.join(args)


CLASSWORLDS_JAR = path.join(CONFIG.intellij, 'plugins', 'maven', 'lib', 'maven3', 'boot', 'plexus-classworlds-2.4.jar')
INTELLIJ_RUNTIME_JAR = path.join(CONFIG.intellij, 'lib', 'idea_rt.jar')

MAVEN_HOME = path.join(CONFIG.intellij, 'plugins', 'maven', 'lib', 'maven3')
CLASSWORLDS_CONF = path.join(CONFIG.intellij, 'plugins', 'maven', 'lib', 'maven3', 'bin', 'm2.conf')
INTELLIJ_LAUNCHER = path.join(CONFIG.intellij, 'bin')

MAVEN_HOME_OPT = get_jvm_opt('maven.home', MAVEN_HOME)
CLASSWORLDS_CONF_OPT = get_jvm_opt('classworlds.conf', CLASSWORLDS_CONF);

LIBCLASSES = path.join(CONFIG.runtree, 'lib', 'classes')
BINCLASSES = path.join(CONFIG.runtree, 'bin', 'classes')
SCRIPTS = path.join(CONFIG.runtree, 'scripts')
LIBEXTCLASSES = path.join(CONFIG.runtree, 'lib', 'ext', 'classes')

BIN_CLASSES_OPT = get_jvm_opt('env.BINCLASS', BINCLASSES)
LIB_CLASSES_OPT = get_jvm_opt('env.LIBCLASS', LIBCLASSES)
LIB_EXT_CLASSES_OPT = get_jvm_opt('env.JAVA_COMMON_LIB_DIR', LIBEXTCLASSES)
SCRIPTS_OPT = get_jvm_opt('env.SCRIPTS', SCRIPTS)

INTELLIJ_LAUNCHER_OPT = get_jvm_opt('idea.launcher.bin.path', INTELLIJ_LAUNCHER)
INTELLIJ_LAUNCHER_PORT_OPT = get_jvm_opt('idea.launcher.port', CONFIG.intellij_launcher_port)

ENCODING_OPT = get_jvm_opt('file.encoding', CONFIG.encoding)

IDEA_VERSION_OPT = get_jvm_opt('idea.version', '15.0.2')

MAVEN_REPO_LOCAL_OPT = get_jvm_opt('maven.repo.local', CONFIG.maven_repo)

ENV_CLIENT_OPT = get_jvm_opt('env.CLIENT', 'ZZ')

FAIL_FAST = get_opt('fail-fast', pref='--')
MVN_SETTING = get_opt('s', CONFIG.mvn_settings_path)
THREADS = get_opt('T', CONFIG.threads)
PROFILES_OPT = get_opt('P', ','.join(CONFIG.profiles))

CLASSPATH_OPT = get_opt('classpath', get_cp(CLASSWORLDS_JAR, INTELLIJ_RUNTIME_JAR))

MAIN_CLASS = 'com.intellij.rt.execution.application.AppMain'
CLASSWORLDS_MAIN_CLASS = 'org.codehaus.classworlds.Launcher'


class ArgumentBuilder:
    _args = []

    def __init__(self):
        pass

    def __iter__(self):
        return self._args.__iter__();

    def add_arg(self, *arg):
        for arg in arg:
            self.__add_arg(arg)
        return self

    def __add_arg(self, arg):
        if not isinstance(arg, str):
            return self.add_arg(*arg)
        self._args.append(arg)


ARGS = ArgumentBuilder().add_arg(CONFIG.java_bin, CONFIG.heap_space, CONFIG.perm_size) \
    .add_arg(MAVEN_HOME_OPT, CLASSWORLDS_CONF_OPT, INTELLIJ_LAUNCHER_PORT_OPT) \
    .add_arg(INTELLIJ_LAUNCHER_OPT, ENCODING_OPT, CLASSPATH_OPT) \
    .add_arg(MAIN_CLASS, CLASSWORLDS_MAIN_CLASS, IDEA_VERSION_OPT) \
    .add_arg(FAIL_FAST, MVN_SETTING, MAVEN_REPO_LOCAL_OPT) \
    .add_arg(BIN_CLASSES_OPT, LIB_CLASSES_OPT, LIB_EXT_CLASSES_OPT) \
    .add_arg(SCRIPTS_OPT, ENV_CLIENT_OPT, THREADS) \
    .add_arg(CONFIG.goals, PROFILES_OPT)

check_call(ARGS, cwd=CONFIG.source_location, shell=True)
