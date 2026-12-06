"""Shared release compiler policy; consumed by source patcher and build audit."""
ADVANCED = ("-fipa-pta", "-mprefer-vector-width=256", "-falign-functions=32",
            "-falign-loops=32", "-floop-nest-optimize", "-fdevirtualize-at-ltrans")
LTO = ("-flto=auto", "-fuse-linker-plugin")
SECTIONS = ("-ffunction-sections", "-fdata-sections")
COMMON = LTO + ADVANCED
# These are coverage expectations for the current release, NOT the patch scope.
# Newly built and shipped libraries must pass the same audit automatically.
REQUIRED_LIBRARIES = frozenset("""
libjava libzip libjimage libnet libnio libawt libfontmanager libverify libjli
libjavajpeg liblcms libawt_xawt libawt_headless libsplashscreen libinstrument
libmanagement libprefs libattach libmanagement_ext libmanagement_agent
libextnet libjsound libj2pkcs11 libj2pcsc libj2gss libjaas libdt_socket libjdwp
libmlib_image libjawt libsctp libsimdsort librmi libjsig libsyslookup
""".split())
OPTIONAL_LIBRARIES = frozenset(("libfreetype", "libfallbackLinker"))
ASSEMBLY_LIBRARIES = {"libjsvml": "Hand-written SIMD transcendental math; no C/C++ IR; l9 entries audited for 32-byte alignment"}
BUILD_ONLY = frozenset(("libsaproc", "libjpackageapplauncheraux"))
RETAINED_EXECUTABLES = frozenset(("java", "keytool", "jcmd", "jfr", "jexec", "jspawnhelper"))
# Signal interposition and system lookup deliberately retain their linker roots.
NO_SECTION_GC = frozenset(("libjsig", "libsyslookup"))
LINK_OPT_EXCEPTIONS = {"libjsig": "-O2", "libsplashscreen": "-Os"}
SEMANTIC_FLAGS = {"libjimage": "-fno-semantic-interposition",
                  "libjsig": "-fsemantic-interposition"}
