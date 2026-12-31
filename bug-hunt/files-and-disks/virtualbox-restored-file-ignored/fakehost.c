// SPDX-License-Identifier: MIT
/*
 * A stand-in for the VirtualBox host, for tests without VirtualBox. It takes
 * the place of vboxsf_wrappers.c: the same questions, answered from a folder
 * of this machine (/tmp/host). The driver above it is the real one.
 */
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/mm.h>
#include <linux/namei.h>
#include <linux/slab.h>
#include "vfsmod.h"

#define HOST "/tmp/host"

int vboxsf_connect(void) { return 0; }
void vboxsf_disconnect(void) { }
int vboxsf_map_folder(struct shfl_string *folder_name, u32 *root) { *root = 1; return 0; }
int vboxsf_unmap_folder(u32 root) { return 0; }
int vboxsf_set_utf8(void) { return 0; }
int vboxsf_set_symlinks(void) { return 0; }

static s64 ns(struct timespec64 t) { return timespec64_to_ns(&t); }

static int fill(const struct path *path, struct shfl_fsobjinfo *info)
{
	struct kstat st;
	int err = vfs_getattr(path, &st, STATX_BASIC_STATS, 0);

	if (err)
		return err;
	memset(info, 0, sizeof(*info));
	info->size = st.size;
	info->allocated = st.blocks * 512;
	info->access_time.ns_relative_to_unix_epoch = ns(st.atime);
	info->modification_time.ns_relative_to_unix_epoch = ns(st.mtime);
	info->change_time.ns_relative_to_unix_epoch = ns(st.ctime);
	info->birth_time.ns_relative_to_unix_epoch = ns(st.ctime);
	info->attr.mode = st.mode;	/* the numbers are the same */
	info->attr.additional = SHFLFSOBJATTRADD_NOTHING;
	return 0;
}

int vboxsf_create(u32 root, struct shfl_string *p, struct shfl_createparms *c)
{
	char *name = kasprintf(GFP_KERNEL, HOST "%s", p->string.utf8);
	u32 f = c->create_flags;
	struct path path;
	struct file *filp;
	int err, flags;
	bool there;

	if (!name)
		return -ENOMEM;
	c->handle = SHFL_HANDLE_NIL;
	err = kern_path(name, 0, &path);
	there = !err;
	if (there) {
		err = fill(&path, &c->info);
		path_put(&path);
		if (err)
			goto out;
	}
	err = 0;
	if (f & SHFL_CF_LOOKUP) {
		c->result = there ? SHFL_FILE_EXISTS : SHFL_FILE_NOT_FOUND;
		goto out;
	}
	if (there && (f & SHFL_CF_ACT_MASK_IF_EXISTS) == SHFL_CF_ACT_FAIL_IF_EXISTS) {
		c->result = SHFL_FILE_EXISTS;
		goto out;
	}
	if (!there && (f & SHFL_CF_ACT_FAIL_IF_NEW)) {
		c->result = SHFL_FILE_NOT_FOUND;
		goto out;
	}
	if (f & SHFL_CF_DIRECTORY) {
		flags = O_RDONLY | O_DIRECTORY;
	} else {
		flags = (f & SHFL_CF_ACCESS_MASK_RW) == SHFL_CF_ACCESS_READWRITE ? O_RDWR :
			(f & SHFL_CF_ACCESS_WRITE) ? O_WRONLY : O_RDONLY;
		if (f & SHFL_CF_ACCESS_APPEND)
			flags |= O_APPEND;
		if (!there)
			flags |= O_CREAT;
		else if ((f & SHFL_CF_ACT_MASK_IF_EXISTS) >= SHFL_CF_ACT_REPLACE_IF_EXISTS)
			flags |= O_TRUNC;
	}
	filp = filp_open(name, flags | O_LARGEFILE, 0666);
	if (IS_ERR(filp)) {
		err = PTR_ERR(filp);
		goto out;
	}
	c->result = there ? (flags & O_TRUNC ? SHFL_FILE_REPLACED : SHFL_FILE_EXISTS) : SHFL_FILE_CREATED;
	c->handle = (uintptr_t)filp;
	err = fill(&filp->f_path, &c->info);
out:
	kfree(name);
	return err;
}

int vboxsf_close(u32 root, u64 h) { return filp_close((struct file *)(uintptr_t)h, NULL); }
int vboxsf_remove(u32 root, struct shfl_string *p, u32 flags) { return -EPERM; }
int vboxsf_rename(u32 root, struct shfl_string *a, struct shfl_string *b, u32 flags) { return -EPERM; }
int vboxsf_readlink(u32 root, struct shfl_string *p, u32 len, u8 *buf) { return -EPERM; }
int vboxsf_symlink(u32 root, struct shfl_string *a, struct shfl_string *b, struct shfl_fsobjinfo *i) { return -EPERM; }

int vboxsf_read(u32 root, u64 h, u64 off, u32 *len, u8 *buf)
{
	loff_t pos = off;
	ssize_t n = kernel_read((struct file *)(uintptr_t)h, buf, *len, &pos);

	if (n < 0)
		return n;
	*len = n;
	return 0;
}

int vboxsf_write(u32 root, u64 h, u64 off, u32 *len, u8 *buf)
{
	loff_t pos = off;
	ssize_t n = kernel_write((struct file *)(uintptr_t)h, buf, *len, &pos);

	if (n < 0)
		return n;
	*len = n;
	return 0;
}

int vboxsf_dirinfo(u32 root, u64 h, struct shfl_string *p, u32 flags, u32 index,
		   u32 *len, struct shfl_dirinfo *buf, u32 *count)
{
	*count = 0;
	*len = 0;
	return 1;	/* no more files: tests open by name */
}

int vboxsf_fsinfo(u32 root, u64 h, u32 flags, u32 *len, void *buf)
{
	struct file *filp = (struct file *)(uintptr_t)h;
	struct shfl_fsobjinfo *info = buf;

	if (flags & SHFL_INFO_VOLUME) {
		memset(buf, 0, *len);
		((struct shfl_volinfo *)buf)->bytes_per_allocation_unit = 4096;
		return 0;
	}
	if (flags & SHFL_INFO_SIZE)
		return vfs_truncate(&filp->f_path, info->size);
	if (flags & SHFL_INFO_SET)
		return 0;	/* dates and modes: not needed here */
	return fill(&filp->f_path, info);
}

#include <linux/vbox_utils.h>
void vbg_err(const char *fmt, ...) { va_list a; va_start(a, fmt); vprintk(fmt, a); va_end(a); }
void vbg_warn(const char *fmt, ...) { va_list a; va_start(a, fmt); vprintk(fmt, a); va_end(a); }
