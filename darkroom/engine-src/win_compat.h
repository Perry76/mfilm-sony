/* Force-included (-include) when M-Film's PC darkroom engine (devtest) is built for
 * Windows with MinGW-w64: the few POSIX calls its simulator files use, mapped onto
 * the C runtime's own. M-Film's sources stay as they are. */
#ifndef WIN_COMPAT_H
#define WIN_COMPAT_H
#ifdef _WIN32
#include <malloc.h>
#include <io.h>
#include <direct.h>
#include <time.h>
#define malloc_usable_size _msize
#define mkdir(path, mode) _mkdir(path)
#endif
#endif
