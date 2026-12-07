%bcond_with cplusplus
%bcond_with docs
%ifnarch %{mips} %{armx} %{riscv}
%bcond_with java
%else
%bcond_with java
%endif

%define major 7
%define libname %mklibname %{name} %{major}
%define libname_cxx %mklibname %{name}_cxx %{major}
%define libname_java %mklibname %{name}_java %{major}
%define devname %mklibname %{name} -d
# b64encode: error: undefined reference to '__aeabi_idiv'
%define _disable_lto 1

Summary:	An open source cryptography library
Name:		beecrypt
Version:	4.2.1
Release:	40
Group:		System/Libraries
License:	LGPLv2+
Url:		https://beecrypt.sourceforge.net/
Obsoletes:	python-%{name} < %{EVRD}
Obsoletes:	%{name}-python < %{EVRD}
Source0:	http://prdownloads.sourceforge.net/beecrypt/%{name}-%{version}.tar.gz
Patch0:		beecrypt-4.1.2-biarch.patch
# AdamW: ugly patch simply defines upstream's odd libaltdir variable to be 
# equal to libdir in one places. Also replaces a similarly weird pythondir
# variable with hardcoded $(libdir)/python2.5 , so will stop working when
# python goes to 2.6. I expect upstream to have a better fix for this issue
# by then, so it won't matter. The problem is that beecrypt tries to set this
# libaltdir variable to /usr/lib or /usr/lib64 depending on the arch in use
# which it tests by grepping the default CFLAGS for --march=x86_64 . Ours
# don't include this, so the test breaks. Upstream should simply be using
# standard libdir variable. (This is mostly fixed now (2008/02), only two
# instances left).
Patch1:		beecrypt-4.2.0-lib64.patch
Patch3:		beecrypt-4.2.1-py_platsitedir.diff
Patch4:		beecrypt-4.2.1-gcc4.7.patch
Patch5:		beecrypt_arm_configure_fix.patch
Patch6:		beecrypt-4.2.1-icu-61.patch
Patch7:		beecrypt-4.2.1-cast-uchar.patch
# blockmode.c calls swapu32 without a declaration. C23 rejects that.
Patch8:		beecrypt-4.2.1-endianness-include.patch

# Refreshing config.guess and regenerating the autotools files needs these.
BuildRequires:	autoconf
BuildRequires:	automake
BuildRequires:	gnu-config
BuildRequires:	m4
BuildRequires:	slibtool
BuildRequires:	make
%if %{with docs}
# MD this is really ridiculous
# try bootstrapping a core package with theses BRs
BuildRequires:	autoconf
BuildRequires:	automake
BuildRequires:	libtool-base
BuildRequires:	slibtool
BuildRequires:	make
BuildRequires:	doxygen
BuildRequires:	graphviz
BuildRequires:	m4
BuildRequires:	tetex-dvips
BuildRequires:	tetex-latex
BuildRequires:	texlive-doublestroke
%endif
%if %{with cplusplus}
BuildRequires:	pkgconfig(icu-uc)
%endif
%if %{with java}
BuildRequires:	java-devel-openjdk
%endif
BuildConflicts:	libreoffice-core

%description
Beecrypt is a general-purpose cryptography library.

%package -n %{libname}
Summary:	An open source cryptography library
Group:		System/Libraries

%description -n %{libname}
Beecrypt is a general-purpose cryptography library.

%package -n %{devname}
Summary:	Files needed for developing applications with beecrypt
Group:		Development/C
%if %{with cplusplus}
Requires:	%{libname_cxx} = %{EVRD}
%endif
%if %{with java}
Requires:	%{libname_java} = %{EVRD}
%endif
Requires:	%{libname} = %{EVRD}
Provides:	%{name}-devel = %{EVRD}

%description -n %{devname}
Beecrypt is a general-purpose cryptography library.  This package contains
files needed for developing applications with beecrypt.

%if %{with cplusplus}
%package -n %{libname_cxx}
Summary:	Files needed for C++ applications using beecrypt
Group:		Development/C++

%description -n %{libname_cxx}
Beecrypt is a general-purpose cryptography library.  This package contains
files needed for using C++ with beecrypt.
%endif

%if %{with java}
%package -n %{libname_java}
Summary:	Files needed for java applications using beecrypt
Group:		Development/C

%description -n %{libname_java}
Beecrypt is a general-purpose cryptography library.  This package contains
files needed for using java with beecrypt.
%endif

%prep
%autosetup -p1

%build
# text relocation error
%ifarch aarch64
%global optflags %{optflags} -O3 -falign-functions=32 -fno-math-errno -fno-trapping-math -fopenmp -fuse-ld=bfd
%else
%global optflags %{optflags} -O3 -falign-functions=32 -fno-math-errno -fno-trapping-math -fopenmp
%endif

export OPENMP_LIBS="-lomp"

export ac_cv_java_include="-I%{_jvmdir}/java/include -I%{_jvmdir}/java/include/linux"
# slibtool keeps its m4 files outside aclocal's default search path.
export ACLOCAL_PATH="/usr/share/slibtool${ACLOCAL_PATH:+:$ACLOCAL_PATH}"
# slibtool provides LT_PATH_LD, not the obsolete AC_PROG_LD name.
cat >> acinclude.m4 << 'EOF'

m4_ifndef([AC_PROG_LD],
[AC_DEFUN([AC_PROG_LD],
[AC_CHECK_TOOL([LD], [ld], [ld])])])
EOF
%configure \
	--enable-shared \
	--enable-static \
	--enable-openmp \
	--without-python \
%if %{with cplusplus}
	--with-cplusplus \
%else
	--without-cplusplus \
%endif
%if %{with java}
	--with-java
%endif

%make_build

%if %{with docs}
pushd include/beecrypt
doxygen
cd c++
doxygen
popd
%endif

# XXX delete next line to build with legacy, non-check aware, rpmbuild.
%check
make check || :
cat /proc/cpuinfo
make bench || :

%install
%make_install

%files -n %{libname}
%{_libdir}/libbeecrypt.so.%{major}*

%files -n %{devname}
%if %{with docs}
%doc BUGS docs/html docs/latex
%endif
%doc README BENCHMARKS
%{_includedir}/%{name}
%if %{with cplusplus}
%{_libdir}/%{name}/base.so
%{_libdir}/%{name}/*.a
%endif
%{_libdir}/*.a
%{_libdir}/*.so

%if %{with cplusplus}
%files -n %{libname_cxx}
%config %{_sysconfdir}/beecrypt.conf
%dir %{_libdir}/%{name}
%{_libdir}/%{name}/base.so.*
%{_libdir}/libbeecrypt_cxx.so.%{major}*
%endif

%if %{with java}
%files -n %{libname_java}
%{_libdir}/libbeecrypt_java.so.%{major}*
%endif
