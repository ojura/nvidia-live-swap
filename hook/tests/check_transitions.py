#!/usr/bin/python3
"""Compile production lifecycle bodies with mocked kernel operations."""
from pathlib import Path
import runpy
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FUNCTION = runpy.run_path(str(ROOT / 'tests/check_nvidia.py'))['function']
SOURCE = (ROOT / 'nvpcf_hook.c').read_text()


def body(name):
    return FUNCTION(SOURCE, name, raw=True)[1]


PREFIX = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <stdarg.h>
#include <sys/types.h>
#ifdef NEGATIVE_ORDER_TEST
#undef assert
#define assert(e) ((e) ? (void)0 : _Exit(77))
#endif
#include "lifecycle.h"
#include "build_id.h"
#include "text.h"
typedef unsigned char u8;
typedef uint64_t u64;
typedef void (*nvpcf_callback)(void *, unsigned int, void *);
typedef int (*nv_start_callback)(void *, void *);
typedef void (*nv_shutdown_callback)(void *, void *, void *);
struct module { int state; const char *version, *name; };
#define module_name(m) ((m)->name)
struct notifier_block { int unused; };
struct work_struct { int unused; };
struct ftrace_ops { int unused; };
struct seq_file;
struct ftrace_regs { unsigned long args[3], ip; };
static void guard_hook(unsigned long, unsigned long, struct ftrace_ops *, struct ftrace_regs *);
static void event_hook(unsigned long, unsigned long, struct ftrace_ops *, struct ftrace_regs *);
typedef unsigned int u32;
struct driver { const char *name; struct module *owner; };
struct acpi_device { struct { bool removable, ejectable, is_dock_station; } flags; struct acpi_device *parent; };
struct device { struct driver *driver; struct { int lock, runtime_error; } power;
    int removable; bool registered; struct acpi_device *companion; };
typedef int (*nv_pm_callback)(struct device *);
struct pci_dev { struct device dev; unsigned int vendor, device, class;
    bool pcie, disconnected, is_thunderbolt, external_facing, untrusted, is_hotplug_bridge;
    unsigned int current_state;
    int pcie_type, config_error; unsigned int pcie_flags, slot_caps;
    struct pci_dev *upstream; };
#define DEVICE_REMOVABLE_NOT_SUPPORTED 0
#define DEVICE_REMOVABLE_UNKNOWN 1
#define DEVICE_FIXED 2
#define DEVICE_REMOVABLE 3
#define PCI_EXP_TYPE_ENDPOINT 0
#define PCI_EXP_TYPE_LEG_END 1
#define PCI_VENDOR_ID_INTEL 0x8086
#define DMI_SYS_VENDOR 1
#define DMI_PRODUCT_NAME 2
#define DMI_PRODUCT_VERSION 3
#define PCI_EXP_TYPE_ROOT_PORT 4
#define PCI_EXP_TYPE_UPSTREAM 5
#define PCI_EXP_TYPE_DOWNSTREAM 6
#define PCI_EXP_FLAGS_SLOT 0x100
#define PCI_EXP_SLTCAP 0x14
#define PCI_EXP_SLTCAP_HPC 0x40
#define PCI_EXP_SLTCAP_HPS 0x20
#define ACPI_COMPANION(dev) ((dev)->companion)
#define to_pci_dev(dev) ((struct pci_dev *)(dev))
#define PCI_VENDOR_ID_NVIDIA 0x10de
#define PCI_BASE_CLASS_DISPLAY 3
#define BUS_NOTIFY_UNBIND_DRIVER 20
#define BUS_NOTIFY_DEL_DEVICE 21
#define BUS_NOTIFY_ADD_DEVICE 22
#define MODULE_STATE_LIVE 1
#define MODULE_STATE_GOING 2
#define NOTIFY_DONE 0
#define NOTIFY_OK 1
#define PM_SUSPEND_PREPARE 10
#define PM_HIBERNATION_PREPARE 11
#define PM_RESTORE_PREPARE 12
#define PM_POST_SUSPEND 13
#define PM_POST_HIBERNATION 14
#define PM_POST_RESTORE 15
#define READ_ONCE(x) (x)
#define WRITE_ONCE(x, v) ((x) = (v))
#define spin_lock_irqsave(lock, flags) ((void)(lock), (flags) = 0)
#define spin_unlock_irqrestore(lock, flags) ((void)(lock), (void)(flags))
#define pr_info(...) ((void)0)
#define pr_err(...) record_error(__VA_ARGS__)
#define pr_crit(...) ((void)0)
#define pr_err_ratelimited(...) ((void)0)
#define NVPCF_CHANGE 0xc0
#define current ((void *)&token)
typedef void *acpi_handle;
#define WARN_ON(x) assert(!(x))
#define THIS_MODULE (&helper)
#define queue_work(...) (++queued)
#define GFP_KERNEL 0
#define kmalloc(size, flags) malloc(size)
#define kfree(ptr) free(ptr)
#define NVPCF_NOTIFY_INDEX 177
#define KPROBE_FLAG_DISABLED 2
struct kretprobe_instance;
struct pt_regs { unsigned long args[2]; };
#define regs_get_kernel_argument(regs, n) ((regs)->args[n])
struct kprobe { void *addr; const char *symbol_name; unsigned int flags; };
struct kretprobe {
    struct kprobe kp;
    int (*handler)(struct kretprobe_instance *, struct pt_regs *);
    int (*entry_handler)(struct kretprobe_instance *, struct pt_regs *);
    int maxactive, nmissed;
};
/* What the kernel holds for the registered probe, and whether it is armed. */
static struct kretprobe *kernel_probe;
static bool kernel_probe_armed;
static struct module helper, old_module, new_module;
static struct driver driver;
static struct pci_dev pci, root_port;
static struct acpi_device endpoint_acpi, root_acpi;
static struct pci_dev *first_pci, *second_pci;
static int pci_refs, bridge_config_reads, endpoint_config_reads;
static const char *dmi_vendor, *dmi_product, *dmi_version;
#define for_each_pci_dev(p) for ((p) = first_pci; (p); (p) = (p) == first_pci ? second_pci : NULL)
static int queued, capture_error, guard_error, rollback_error, drains, self_puts;
static int old_calls, new_calls, resolutions;
static int config_error, config_checks, system_barriers, resume_queued, work_joins;
static char *expected_nvidia_build_id = "000102";
static unsigned char note_bytes[128];
static size_t note_size;
static int note_error, note_reads;
static const char *gpu_info_text;
static int token;
static bool linux_active, internal_in_use, patched, tls_failure, present, power_emits_event;
static int linux_refs, native_refs, block_error, unblock_error, block_calls, unblock_calls;
static int actual_dispatches, owner_puts, effective_error, ordinary_starts;
static bool inventory_ok;
static unsigned int graces, wait_mask, invalidations, within_calls, redirects;
static bool joined_work, drain_complete, expect_old_symbols;
static struct {
    int lock, action, delivery, guard_ops, event_ops;
    int starting_calls, opening_calls, shutdown_calls, unsettled_thaws, redirected;
    u64 thaw_restores, thaw_failures;
    struct kretprobe observer;
    u64 observer_missed_total;
    struct work_struct replay_work, resume_work;
    struct nh_state state;
    u64 scope_epoch;
    void *open_task;
    bool would_initialize;
    struct nh_replay_control replay;
    enum nh_phase phase;
    struct nh_owner owner;
    struct { unsigned char b[16]; } gpu_uuid;
    struct nh_owner_ops owner_ops;
    struct nh_fine_ops fine_ops;
    int (*proc_power_show)(struct seq_file *, void *);
    int (*proc_info_show)(struct seq_file *, void *);
    bool fine_held;
    int fine_release_error;
    void *dispatch_task;
    bool dispatch_seen;
    struct module *nvidia_module;
    struct nh_build_id expected_build_id;
    char actual_build_id[NH_BUILD_ID_HEX_SIZE];
    bool build_id_verified;
    struct pci_dev *pci;
    bool accepting, fine_verified, observer_registered, event_registered, uuid_valid;
    bool guards_registered, guard_accepting, legacy_safe, target_unavailable;
    bool nvidia_ref, self_ref, power_hold, auto_resume, block_initialization;
    bool retirement_failed, guard_poisoned, legacy_blocked, exiting;
    int last_error;
    char nvidia_version[64];
    nvpcf_callback original;
    nv_start_callback original_open, original_start;
    nv_shutdown_callback original_shutdown;
    nv_pm_callback original_restore;
    void (*acpi_cleanup)(void);
    unsigned long open_ip, start_ip, shutdown_ip, thaw_ip, restore_ip;
    void *data, *handle;
} h;
static int old_get(const unsigned char *uuid, void *stack)
{ (void)uuid; (void)stack; old_calls++; return 0; }
static int new_get(const unsigned char *uuid, void *stack)
{ (void)uuid; (void)stack; new_calls++; return 0; }
static char last_error_message[768];
static const char *phase_names[] = { "starting", "waiting", "active", "quiesced", "suspended", "guard-only", "unavailable", "detached" };
static void record_error(const char *format, ...)
{
    va_list args; va_start(args, format);
    vsnprintf(last_error_message, sizeof(last_error_message), format, args);
    va_end(args);
}
static void dummy(void) { }
static bool caller_in_hook;
/* Every traced function is in NVIDIA's module. Its caller is in the hook's
 * module only when a case says so.
 */
static bool within_module(unsigned long ip, struct module *module)
{ (void)ip; within_calls++; assert(module); return module == &helper ? caller_in_hook : true; }
static void ftrace_regs_set_instruction_pointer(struct ftrace_regs *regs, unsigned long ip)
{ assert(regs); redirects++; regs->ip = ip; }
static unsigned long ftrace_regs_get_argument(struct ftrace_regs *regs, unsigned int arg)
{ assert(regs && arg < 3); return regs->args[arg]; }
static void atomic_inc(int *value) { (*value)++; }
static int atomic_read(const int *value) { return *value; }
static bool atomic_dec_and_test(int *value) { return --*value == 0; }
static void atomic_set(int *value, int to) { *value = to; }
static int atomic_dec_if_positive(int *value) { return *value > 0 ? --*value : *value - 1; }
#define wake_up_all(queue) ((void)0)
static int guarded_open(void *a, void *b) { (void)a; (void)b; assert(false); return 0; }
static int guarded_start(void *a, void *b);
static void guarded_shutdown(void *a, void *b, void *c)
{ (void)a; (void)b; (void)c; assert(false); }
static void capture_event(void *a, unsigned int b, void *c)
{ (void)a; (void)b; (void)c; assert(false); }
static void assert_old_symbols(void)
{
    if (!expect_old_symbols) return;
    assert(h.nvidia_module == &old_module && h.owner_ops.get == old_get);
    assert(h.owner_ops.put && h.owner_ops.free && h.fine_ops.block && h.fine_ops.unblock);
    assert(h.original == (nvpcf_callback)dummy &&
           h.original_open == (nv_start_callback)dummy &&
           h.original_start == (nv_start_callback)dummy &&
           h.original_shutdown == (nv_shutdown_callback)dummy);
    assert(h.acpi_cleanup == dummy && h.open_ip == 123 && h.start_ip == 123 && h.shutdown_ip == 123);
    assert(h.thaw_ip == 123 && h.restore_ip == 123 && h.original_restore);
    assert(h.data == &token && h.handle == &token);
    assert(h.proc_power_show && h.proc_info_show);
}
static void record_grace(void)
{
    assert_old_symbols();
    assert(!h.guard_accepting && !h.accepting && !h.replay.enabled);
    guard_hook(1, 2, NULL, NULL);
    event_hook(1, 2, NULL, NULL);
    assert(!within_calls && !redirects);
    if (!(graces & 1u)) {
        wait_mask = 0;
        joined_work = drain_complete = false;
    } else {
        assert(wait_mask == 3 && joined_work);
        drain_complete = true;
    }
    graces++;
}
static void record_wait(const char *queue)
{
    assert_old_symbols();
    assert((graces & 1u) && !drain_complete);
    if (strstr(queue, "guard_wait")) {
        assert(!(wait_mask & 1u));
        h.starting_calls = h.opening_calls = h.shutdown_calls = 0;
        wait_mask |= 1u;
    } else {
        assert(strstr(queue, "redirect_wait") && !(wait_mask & 2u));
        h.redirected = 0;
        wait_mask |= 2u;
    }
}
#define synchronize_rcu_tasks() record_grace()
#define wait_event(queue, condition) do { record_wait(#queue); assert(condition); } while (0)

static bool pending(void) { return nh_pending(&h.state) != 0; }
static void set_error(int error) { h.last_error = error; }
static void mutex_lock(int *lock) { (void)lock; }
static void mutex_unlock(int *lock) { (void)lock; }
static void unlock_action(void) { }
static int start_capture(void)
{ if (!capture_error) h.event_registered = true; return capture_error; }
static int stop_capture(void)
{ if (!capture_error) { h.event_registered = h.accepting = h.replay.enabled = false; } return capture_error; }
static int stop_guards(void)
{
    h.guard_accepting = false;
    if (!guard_error) h.guards_registered = false;
    return guard_error;
}
static void release_active(bool gone)
{ (void)gone; if (h.power_hold) { assert(linux_refs > 0); linux_refs--; h.power_hold = false; } }
static int hold_active(void)
{ if (!h.power_hold) { linux_active = true; linux_refs++; h.power_hold = true; } return 0; }
static int initial_rollback(void *ctx) { (void)ctx; return rollback_error; }
static bool try_module_get(struct module *m) { return m->state == MODULE_STATE_LIVE; }
static void __module_get(struct module *m) { assert(m == &helper); }
static void module_put(struct module *m) { assert(m == &helper); self_puts++; }
static void strscpy(char *dest, const char *src, size_t size)
{ assert(strlen(src) < size); memcpy(dest, src, strlen(src) + 1); }
static int power_failure(int error)
{ h.state.power_failures++; h.last_error = error; return error; }
static int pm_runtime_get_if_active(struct device *dev)
{ (void)dev; if (!linux_active) return 0; linux_refs++; return 1; }
static int pm_runtime_resume_and_get(struct device *dev)
{ (void)dev; linux_active = true; linux_refs++; return 0; }
static void pm_runtime_put(struct device *dev)
{ (void)dev; assert(linux_refs > 0); linux_refs--; }
static bool pci_device_is_present(struct pci_dev *dev)
{ assert(dev == &pci); endpoint_config_reads++; return present && linux_active; }
/* register_kretprobe and unregister_kretprobe as Ubuntu's 7.0.0-42 kernel
 * implements them (kernel/kprobes.c:1518-1523, 1683-1754, 1775-1842 and
 * 2264-2333; 7.0.0-38 and 6.8.0-149 have the same rules). A probe with both
 * an address and a symbol name is refused. Registration keeps
 * KPROBE_FLAG_DISABLED from the caller's struct, clears the other flags,
 * resolves the address, and arms the probe only if that flag is clear.
 * Unregistration sets the flag and leaves the resolved address in the struct.
 */
static int register_kretprobe(struct kretprobe *probe)
{
    assert(!kernel_probe && probe->handler && probe->entry_handler && probe->maxactive > 0);
    if (!probe->kp.addr == !probe->kp.symbol_name) return -EINVAL;
    probe->kp.flags &= KPROBE_FLAG_DISABLED;
    probe->kp.addr = &kernel_probe;
    probe->nmissed = 0;
    kernel_probe = probe;
    kernel_probe_armed = !(probe->kp.flags & KPROBE_FLAG_DISABLED);
    return 0;
}
static void unregister_kretprobe(struct kretprobe *probe)
{
    assert(kernel_probe == probe);
    probe->kp.flags |= KPROBE_FLAG_DISABLED;
    kernel_probe = NULL;
    kernel_probe_armed = false;
}
/* NVIDIA's dispatcher runs and returns. Only an armed probe calls the hook's
 * handlers, which record the dispatch.
 */
static void rm_dispatch(unsigned int index)
{
    struct pt_regs regs = { { 0, index } };
    if (kernel_probe && kernel_probe_armed && !kernel_probe->entry_handler(NULL, &regs))
        kernel_probe->handler(NULL, &regs);
}
static int block_fine(const unsigned char *uuid, void *stack)
{
    (void)uuid; (void)stack;
    assert(linux_refs > 0 && linux_active);
    block_calls++;
    if (block_error) return block_error;
    native_refs++;
    internal_in_use = true;
    if (power_emits_event) rm_dispatch(NVPCF_NOTIFY_INDEX);
    return 0;
}
static int unblock_fine(const unsigned char *uuid, void *stack)
{
    (void)uuid; (void)stack;
    assert(linux_refs > 0 && linux_active && native_refs > 0);
    unblock_calls++;
    if (unblock_error) return unblock_error;
    native_refs--;
    internal_in_use = native_refs > 0;
    return 0;
}
static void original_callback(void *handle, unsigned int event, void *data)
{
    (void)handle; (void)data; assert(event == NVPCF_CHANGE && linux_active);
    if ((patched && !internal_in_use) || tls_failure) return;
    actual_dispatches++;
    rm_dispatch(NVPCF_NOTIFY_INDEX);
}
static void owner_put(const unsigned char *uuid, void *stack)
{ (void)uuid; (void)stack; assert(!native_refs && !h.fine_held && linux_refs > 0); owner_puts++; }
static void stack_free(void *stack) { (void)stack; assert(!native_refs && !h.fine_held); }
static unsigned int lock_system_sleep(void) { system_barriers++; return 0; }
static void unlock_system_sleep(unsigned int flags) { (void)flags; }
static void device_lock(struct device *dev) { (void)dev; }
static void device_unlock(struct device *dev) { (void)dev; }
static void cancel_work_sync(struct work_struct *work)
{ (void)work; assert_old_symbols(); work_joins++; if (graces & 1u) { assert(wait_mask == 3); joined_work = true; drains++; } }
static void schedule_work(struct work_struct *work) { (void)work; resume_queued++; }
static int check_configuration(void) { config_checks++; return config_error; }
static int prepare_open_locked(void);
static int quiesce_flush(void);
static void unpin_nvidia(void) { h.nvidia_ref = false; }
static ssize_t read_blob(const char *name, void *data, size_t size)
{
    assert(h.nvidia_ref && h.nvidia_module && h.nvidia_module->state == MODULE_STATE_LIVE);
    assert(!strcmp(name, "/sys/module/nvidia/notes/.note.gnu.build-id"));
    note_reads++;
    if (note_error) return note_error;
    assert(note_size <= size);
    memcpy(data, note_bytes, note_size);
    return (ssize_t)note_size;
}
static bool device_is_registered(struct device *dev) { return dev->registered; }
static bool pci_dev_is_disconnected(struct pci_dev *dev) { return dev->disconnected; }
static bool pci_is_pcie(struct pci_dev *dev) { return dev->pcie; }
static int pci_pcie_type(struct pci_dev *dev) { return dev->pcie_type; }
static struct pci_dev *pci_upstream_bridge(struct pci_dev *dev) { return dev->upstream; }
static struct acpi_device *acpi_dev_parent(struct acpi_device *adev) { return adev->parent; }
static const char *dmi_get_system_info(int field)
{ return field == DMI_SYS_VENDOR ? dmi_vendor : field == DMI_PRODUCT_NAME ? dmi_product : dmi_version; }
static bool dmi_match(int field, const char *value)
{ return dmi_get_system_info(field) && !strcmp(dmi_get_system_info(field), value); }
static struct pci_dev *pci_dev_get(struct pci_dev *dev) { if (dev) pci_refs++; return dev; }
static void pci_dev_put(struct pci_dev *dev) { if (dev) pci_refs--; }
static bool inventory_matches(void) { return inventory_ok; }
static const char *pci_name(struct pci_dev *dev) { (void)dev; return "0000:01:00.0"; }
static int read_gpu_text(const char *name, int (*show)(struct seq_file *, void *), char *buf, size_t size)
{ assert(name && show && strlen(gpu_info_text) < size); memcpy(buf, gpu_info_text, strlen(gpu_info_text) + 1); return 0; }
static int uuid_parse(const char *text, void *uuid)
{ if (strcmp(text, "00112233-4455-6677-8899-aabbccddeeff")) return -EINVAL; memset(uuid, 0x11, 16); return 0; }
static int stack_alloc(void **stack) { *stack = NULL; return 0; }
static int check_legacy_methods(void) { return 0; }
static int kernel_notifier_mode(void) { return 0; }
static int effective_fine(void) { return effective_error; }
static int ordinary_start(void *nv, void *sp)
{ (void)nv; (void)sp; ordinary_starts++; effective_error = 0; gpu_info_text = "GPU UUID: GPU-00112233-4455-6677-8899-aabbccddeeff\n"; return 0; }
static unsigned long event_symaddr(unsigned long address) { return address; }
/* NVIDIA's suspend count as nvidia_suspend and nvidia_resume keep it, and the
 * PM callbacks that change it (kernel-open/nvidia/nv.c:4748-4932 and 5176-5236
 * in 615.71.09). The first suspend does the work and sets the flag. While the
 * flag is set, a further suspend only counts. A resume takes one off the
 * count, and resumes the GPU and clears the flag only at zero. An
 * uninitialized GPU is left as it is. With PreserveVideoMemoryAllocations,
 * which the supported configuration has, a callback refuses to suspend a GPU
 * that NVIDIA's PM notifier has not suspended.
 */
struct nv_model { bool suspended, uninitialized; int count, suspends, resumes; };
static struct nv_model nv;
static int restore_error;
static bool folded_thaw, folded_restore;
static int nvidia_suspend(bool from_notifier)
{
    if (nv.uninitialized) return 0;
    if (nv.suspended) { nv.count++; return 0; }
    if (!from_notifier) return -EIO;
    nv.suspends++;
    nv.suspended = true;
    return 0;
}
static int nvidia_resume(void)
{
    if (!nv.suspended) return 0;
    if (nv.count) { nv.count--; return 0; }
    nv.resumes++;
    nv.suspended = false;
    return 0;
}
static int nv_pmops_suspend(struct device *dev)
{
    int error = nvidia_suspend(false);
    (void)dev;
    if (error) nvidia_resume();
    return error;
}
static int nv_pmops_resume(struct device *dev) { (void)dev; return nvidia_resume(); }
static int nv_pmops_freeze(struct device *dev) { return nv_pmops_suspend(dev); }
static int nv_pmops_thaw(struct device *dev) { (void)dev; return 0; }
static int nv_pmops_restore(struct device *dev)
{ (void)dev; return restore_error ? restore_error : nvidia_resume(); }
static int nv_pmops_poweroff(struct device *dev) { (void)dev; return 0; }
static int resolve_nvidia(const char *name, unsigned long *address)
{
    assert(h.build_id_verified && h.nvidia_ref && note_reads > 0);
    resolutions++;
    *address = (unsigned long)dummy;
    if (!strcmp(name, "nvidia:nvidia_modeset_rm_ops_alloc_stack"))
        *address = (unsigned long)stack_alloc;
    if (!strcmp(name, "nvidia:nvidia_modeset_rm_ops_free_stack"))
        *address = (unsigned long)stack_free;
    if (!strcmp(name, "nvidia:nvidia_dev_put_uuid"))
        *address = (unsigned long)owner_put;
    if (!strcmp(name, "nvidia:nvidia_dev_get_uuid"))
        *address = (unsigned long)new_get;
    if (!strcmp(name, "nvidia:nvidia_dev_block_gc6"))
        *address = (unsigned long)block_fine;
    if (!strcmp(name, "nvidia:nvidia_dev_unblock_gc6"))
        *address = (unsigned long)unblock_fine;
    if (!strcmp(name, "nvidia:nv_pmops_thaw"))
        *address = (unsigned long)nv_pmops_thaw;
    if (!strcmp(name, "nvidia:nv_pmops_restore"))
        *address = (unsigned long)nv_pmops_restore;
    if (!strcmp(name, "nvidia:nv_pmops_poweroff"))
        *address = (unsigned long)(folded_thaw ? nv_pmops_thaw : nv_pmops_poweroff);
    if (!strcmp(name, "nvidia:nv_pmops_resume"))
        *address = (unsigned long)(folded_restore ? nv_pmops_restore : nv_pmops_resume);
    return 0;
}
static int ftrace_set_filter_ip(void *ops, unsigned long ip, int remove, int reset)
{ (void)ops; (void)ip; (void)remove; (void)reset; return 0; }
static int register_ftrace_function(void *ops) { (void)ops; return 0; }
'''

FUNCTIONS = (
    ('int', 'observer_entry', 'struct kretprobe_instance *instance, struct pt_regs *regs'),
    ('int', 'observer_return', 'struct kretprobe_instance *instance, struct pt_regs *regs'),
    ('int', 'start_observer', 'void'),
    ('void', 'stop_observer', 'void'),
    ('int', 'verify_nvidia_build_id', 'void'),
    ('int', 'acquire_fine_reference', 'void'),
    ('int', 'release_fine_reference', 'void'),
    ('int', 'cleanup_fine_reference_if_active', 'void'),
    ('int', 'deliver_one', 'bool force'),
    ('int', 'put_gpu', 'void'),
    ('int', 'supported_internal_path', 'struct pci_dev *gpu'),
    ('int', 'find_gpu', 'void'),
    ('int', 'check_target_scope_locked', 'u64 *epoch'),
    ('int', 'admit_target_scope', 'u64 epoch'),
    ('int', 'get_gpu_locked', 'void'),
    ('void', 'activate_capture', 'void'),
    ('int', 'lifecycle_restore', 'void *unused'),
    ('int', 'guarded_start', 'void *nv, void *sp'),
    ('void', 'guard_hook', 'unsigned long ip, unsigned long parent_ip, struct ftrace_ops *ops, struct ftrace_regs *regs'),
    ('void', 'event_hook', 'unsigned long ip, unsigned long parent_ip, struct ftrace_ops *ops, struct ftrace_regs *regs'),
    ('void', 'drain_disabled_redirects', 'void'),
    ('void', 'invalidate_nvidia_symbols', 'void'),
    ('int', 'pin_nvidia_locked', 'void'),
    ('int', 'start_guards', 'void'),
    ('bool', 'attachment_blocked', 'void'),
    ('int', 'attach_locked', 'bool activate'),
    ('int', 'prepare_open_locked', 'void'),
    ('bool', 'waiting_for_initializer', 'int error'),
    ('void', 'resume_work', 'struct work_struct *work'),
    ('void', 'settle_thaws', 'void'),
    ('int', 'pm_notify', 'struct notifier_block *nb, unsigned long action, void *unused'),
    ('void', 'mark_scope_unavailable', 'void'),
    ('int', 'bus_notify', 'struct notifier_block *nb, unsigned long action, void *dev'),
    ('int', 'request_resume', 'void'),
    ('int', 'module_notify', 'struct notifier_block *nb, unsigned long action, void *data'),
    ('int', 'retry_retirement', 'void'),
    ('int', 'preflight', 'void'),
    ('int', 'lifecycle_stop', 'void *unused'),
    ('int', 'lifecycle_hold', 'void *unused'),
    ('int', 'lifecycle_dispatch', 'void *unused'),
    ('void', 'lifecycle_unhold', 'void *unused'),
    ('int', 'lifecycle_release', 'void *unused'),
    ('void', 'lifecycle_observer_stop', 'void *unused'),
)

TESTS = r'''
static void reset(void)
{
    memset(&h, 0, sizeof(h));
    kernel_probe = NULL;
    kernel_probe_armed = false;
    queued = capture_error = guard_error = rollback_error = drains = self_puts = 0;
    memset(&nv, 0, sizeof(nv));
    restore_error = 0;
    caller_in_hook = folded_thaw = folded_restore = false;
    old_calls = new_calls = resolutions = 0;
    graces = wait_mask = invalidations = within_calls = redirects = 0;
    joined_work = drain_complete = expect_old_symbols = false;
    old_module = (struct module){ MODULE_STATE_GOING, "old", "nvidia" };
    new_module = (struct module){ MODULE_STATE_LIVE, "replacement", "nvidia" };
    driver = (struct driver){ "nvidia", &new_module };
    memset(&pci, 0, sizeof(pci)); memset(&root_port, 0, sizeof(root_port));
    memset(&endpoint_acpi, 0, sizeof(endpoint_acpi)); memset(&root_acpi, 0, sizeof(root_acpi));
    last_error_message[0] = 0;
    pci.current_state = root_port.current_state = 4;
    pci.dev.driver = &driver;
    pci.dev.registered = root_port.dev.registered = true;
    pci.dev.companion = &endpoint_acpi; root_port.dev.companion = &root_acpi;
    pci.pcie = root_port.pcie = true;
    pci.pcie_type = PCI_EXP_TYPE_LEG_END; root_port.pcie_type = PCI_EXP_TYPE_ROOT_PORT;
    pci.device = 0x2860; root_port.vendor = PCI_VENDOR_ID_INTEL; root_port.device = 0xa70d;
    endpoint_acpi.parent = &root_acpi;
    endpoint_acpi.flags.removable = endpoint_acpi.flags.ejectable = true;
    root_port.is_hotplug_bridge = true;
    dmi_vendor = "LENOVO"; dmi_product = "83FD"; dmi_version = "Legion 7 16IRX9";
    pci.upstream = &root_port; root_port.pcie_flags = PCI_EXP_FLAGS_SLOT;
    first_pci = &pci; second_pci = NULL; pci_refs = bridge_config_reads = endpoint_config_reads = 0;
    pci.vendor = PCI_VENDOR_ID_NVIDIA; pci.class = PCI_BASE_CLASS_DISPLAY << 16;
    inventory_ok = true; effective_error = ordinary_starts = 0;
    h.pci = &pci;
    memset(note_bytes, 0, sizeof(note_bytes));
    note_bytes[0] = 4; note_bytes[4] = 3; note_bytes[8] = 3;
    memcpy(note_bytes + 12, "GNU", 4);
    note_bytes[17] = 1; note_bytes[18] = 2; note_size = 19;
    note_error = note_reads = 0;
    assert(!nh_parse_build_id(expected_nvidia_build_id, &h.expected_build_id));
    h.build_id_verified = true;
    h.proc_power_show = h.proc_info_show = (int (*)(struct seq_file *, void *))dummy;
    config_error = config_checks = system_barriers = resume_queued = work_joins = 0;
    linux_active = internal_in_use = patched = tls_failure = power_emits_event = false;
    present = true;
    linux_refs = native_refs = block_error = unblock_error = 0;
    block_calls = unblock_calls = actual_dispatches = owner_puts = 0;
    h.fine_ops = (struct nh_fine_ops){ block_fine, unblock_fine };
    h.owner_ops.put = owner_put;
    h.owner_ops.free = stack_free;
    h.owner_ops.alloc = stack_alloc;
    gpu_info_text = "Model: GPU without a cached UUID\n";
}
static void test_actual_drain(void)
{
    reset();
    h.nvidia_module = &old_module;
    h.guard_accepting = h.accepting = h.replay.enabled = true;
    h.starting_calls = h.opening_calls = h.shutdown_calls = h.redirected = 1;
    drain_disabled_redirects();
    assert(graces == 2 && wait_mask == 3 && joined_work && drain_complete);
    assert(!h.guard_accepting && !h.accepting && !h.replay.enabled);
    assert(!h.starting_calls && !h.opening_calls && !h.shutdown_calls && !h.redirected);
    assert(!invalidations && !within_calls && !redirects && work_joins == 1);
}
static void test_disabled_handlers_without_module(void)
{
    unsigned int flags;
    for (flags = 0; flags < 2; ++flags) {
        reset();
        h.accepting = h.guard_accepting = flags != 0;
        guard_hook(1, 2, NULL, NULL);
        event_hook(1, 2, NULL, NULL);
        assert(!within_calls && !redirects);
    }
}
static void test_actual_restore(void)
{
    reset();
    h.owner.held = h.guards_registered = h.legacy_safe = true;
    assert(!start_observer() && h.observer_registered);
    h.accepting = true;
    h.phase = QUIESCED;
    h.fine_verified = false;
    h.last_error = -EOPNOTSUPP;
    nh_receive(&h.state, true);
    assert(!lifecycle_restore(NULL));
    assert(h.phase == QUIESCED && h.accepting && !h.replay.enabled);
    assert(h.last_error == -EOPNOTSUPP && queued == 0 && pending());
    assert(!nh_monitoring_active(h.phase, &h.replay, h.accepting, h.fine_verified));
    h.phase = WAITING;
    h.fine_verified = true;
    activate_capture();
    assert(h.phase == ACTIVE && h.replay.enabled && h.last_error == 0);
    assert(queued == 1 && pending());
}
static void test_actual_retirement(void)
{
    unsigned int fault, reuse, failure;
    for (failure = 1; failure < 4; ++failure)
    for (fault = 0; fault < 2; ++fault)
    for (reuse = 0; reuse < 2; ++reuse) {
        reset();
        h.nvidia_module = &old_module;
        h.guards_registered = h.guard_accepting = h.self_ref = true;
        h.event_registered = true;
        h.owner_ops.get = old_get;
        h.data = h.handle = &token;
        h.original_open = (nv_start_callback)dummy;
        h.original_start = (nv_start_callback)dummy;
        h.original_shutdown = (nv_shutdown_callback)dummy;
        h.original = (nvpcf_callback)dummy;
        h.acpi_cleanup = dummy;
        h.open_ip = h.start_ip = h.shutdown_ip = h.thaw_ip = h.restore_ip = 123;
        h.original_restore = nv_pmops_restore;
        guard_error = (failure & 1u) ? -ENODEV : 0;
        capture_error = (failure & 2u) ? -ENODEV : 0;
        expect_old_symbols = true;
        h.starting_calls = h.opening_calls = h.shutdown_calls = h.redirected = 1;
        assert(module_notify(NULL, MODULE_STATE_GOING, &old_module) == NOTIFY_DONE);
        assert(h.retirement_failed && !h.guard_accepting);
        assert(h.guards_registered == ((failure & 1u) != 0));
        assert(h.event_registered == ((failure & 2u) != 0));
        assert(h.phase == UNAVAILABLE && h.last_error == -ENODEV && drains == 1);
        assert(h.self_ref && !self_puts && !h.nvidia_module && !h.owner_ops.get);
        assert(!h.original && !h.original_open && !h.original_start && !h.original_shutdown);
        assert(!h.acpi_cleanup && !h.open_ip && !h.start_ip && !h.shutdown_ip);
        assert(!h.thaw_ip && !h.restore_ip && !h.original_restore);
        assert(!h.data && !h.handle && !h.fine_ops.block && !h.fine_ops.unblock);
        assert(!h.proc_power_show && !h.proc_info_show);
        /* A replacement can even occupy the old module's address. Neither
         * attachment check may resolve or reuse addresses from the module
         * whose hooks could not be unregistered.
         */
        if (reuse) {
            old_module.state = MODULE_STATE_LIVE;
            driver.owner = &old_module;
        }
        assert(pin_nvidia_locked() == -EUCLEAN);
        assert(start_guards() == -EUCLEAN);
        assert(!resolutions && !old_calls && !new_calls);
        assert(retry_retirement() == -ENODEV && h.retirement_failed);
        guard_error = capture_error = 0;
        h.guard_poisoned = fault != 0;
        assert(retry_retirement() == (fault ? -EUCLEAN : 0));
        assert(!h.retirement_failed && !h.guards_registered);
        assert(h.guard_poisoned == (fault != 0));
        assert(h.phase == (fault ? UNAVAILABLE : DETACHED));
        if (fault) {
            assert(!nh_may_unpin_helper(1, 1, 0, h.guard_poisoned));
            continue;
        }
        assert(!pin_nvidia_locked());
        assert(!start_guards() && resolutions > 0 && h.owner_ops.get == new_get);
        assert(!h.owner_ops.get(NULL, NULL));
        assert(new_calls == 1 && old_calls == 0);
    }
}
static const struct nh_lifecycle_ops delivery_ops = {
    .stop_capture = lifecycle_stop, .hold_active = lifecycle_hold,
    .dispatch = lifecycle_dispatch, .restore_capture = lifecycle_restore,
    .release_active = lifecycle_unhold, .release_owner = lifecycle_release,
    .stop_observer = lifecycle_observer_stop,
};
static int quiesce_flush(void)
{
    struct nh_quiesce_result result = nh_quiesce(NULL, &delivery_ops);
    if (!result.error) unpin_nvidia();
    return result.error;
}
static void prepare_delivery(bool use_patch)
{
    reset();
    patched = use_patch;
    h.owner.held = h.owner.stack_ready = h.nvidia_ref = true;
    h.guards_registered = h.legacy_safe = true;
    assert(!start_observer() && h.observer_registered && kernel_probe_armed);
    h.fine_verified = h.accepting = h.event_registered = h.replay.enabled = true;
    h.phase = ACTIVE;
    h.original = original_callback;
    h.data = &token;
    nh_receive(&h.state, true);
}
static void test_actual_two_state_delivery(void)
{
    unsigned int patch;
    for (patch = 0; patch < 2; ++patch) {
        struct nh_quiesce_result result;
        prepare_delivery(patch != 0);
        assert(deliver_one(false) == -EAGAIN);
        assert(!block_calls && !linux_refs && !linux_active && pending());
        if (patched) {
            /* Linux resume alone repeatedly leaves NVIDIA IDLE_INDICATED. */
            assert(!pm_runtime_resume_and_get(&pci.dev));
            original_callback(NULL, NVPCF_CHANGE, &token);
            assert(!h.dispatch_seen && !internal_in_use && pending());
            pm_runtime_put(&pci.dev);
        }
        assert(!preflight());
        assert(!pending() && actual_dispatches == 1 && block_calls == 1 && unblock_calls == 1);
        assert(!linux_refs && !native_refs && !h.fine_held && h.owner.held);
        /* Final detach must also succeed when Linux reports ACTIVE but
         * NVIDIA reports IDLE_INDICATED.
         */
        nh_receive(&h.state, true);
        assert(!internal_in_use && linux_active);
        result = nh_quiesce(NULL, &delivery_ops);
        assert(!result.error && !result.restore_error && !h.owner.held);
        assert(actual_dispatches == 2 && block_calls == 2 && unblock_calls == 2);
        assert(!linux_refs && !native_refs && !h.fine_held && owner_puts == 1);
    }
    prepare_delivery(true);
    block_error = -EINVAL;
    assert(deliver_one(true) == -EINVAL && pending());
    assert(!linux_refs && !native_refs && !unblock_calls && !h.fine_held);
    prepare_delivery(true);
    tls_failure = power_emits_event = true;
    assert(deliver_one(true) == -EIO && pending());
    assert(block_calls == 1 && unblock_calls == 1 && !linux_refs && !native_refs);
    prepare_delivery(true);
    unblock_error = -ENODEV;
    {
        struct nh_quiesce_result result = nh_quiesce(NULL, &delivery_ops);
        assert(result.error == -ENODEV && !result.restore_error);
    }
    assert(!pending() && actual_dispatches == 1); /* Observed dispatch is reported. */
    assert(h.fine_held && native_refs == 1 && !linux_refs);
    assert(h.owner.held && h.owner.stack_ready && h.nvidia_ref && !owner_puts);
    assert(h.phase == QUIESCED && h.accepting && !h.replay.enabled);
    assert(put_gpu() == -EBUSY && h.owner.held && h.owner.stack_ready);
    unblock_error = 0;
    assert(!preflight()); /* Zero pending still cleans the outstanding reference. */
    assert(!h.fine_held && !native_refs && !linux_refs && !h.fine_release_error);
    assert(actual_dispatches == 1 && block_calls == 1 && unblock_calls == 2);
    activate_capture();
    assert(h.phase == ACTIVE && h.replay.enabled);
    assert(!nh_quiesce(NULL, &delivery_ops).error);
    assert(owner_puts == 1 && !h.owner.held && !native_refs && !linux_refs);
}
static void test_actual_pm_admission(void)
{
    unsigned int late, failure;
    for (late = 0; late < 2; ++late)
    for (failure = 0; failure < 4; ++failure) {
        prepare_delivery(true);
        h.nvidia_module = &new_module;
        h.block_initialization = true;
        h.last_error = -EIO;
        if (!late) {
            if (failure == 0) h.retirement_failed = true;
            if (failure == 1) h.guard_poisoned = true;
            if (failure == 2) h.legacy_blocked = true;
            if (failure == 3) h.state.stale = true;
            h.phase = UNAVAILABLE;
        }
        assert(pm_notify(NULL, PM_SUSPEND_PREPARE, NULL) == NOTIFY_OK);
        if (late) {
            assert(h.phase == SUSPENDED && h.auto_resume);
            if (failure == 0) h.retirement_failed = true;
            if (failure == 1) h.guard_poisoned = true;
            if (failure == 2) h.legacy_blocked = true;
            if (failure == 3) h.state.stale = true;
        }
        assert(pm_notify(NULL, PM_POST_SUSPEND, NULL) == NOTIFY_DONE);
        assert(resume_queued == 1 && work_joins == 1 && !system_barriers);
        resume_work(NULL);
        assert(h.phase == UNAVAILABLE && !h.replay.enabled && !h.replay.paused);
        assert(h.last_error == -EIO && h.block_initialization && !h.auto_resume);
        assert(h.owner.held && h.nvidia_ref && !config_checks && !resolutions);
        assert(attach_locked(true) == -EUCLEAN && !config_checks);
        assert(system_barriers == 1);
    }
    prepare_delivery(true);
    h.nvidia_module = &new_module;
    assert(pm_notify(NULL, PM_SUSPEND_PREPARE, NULL) == NOTIFY_OK);
    assert(pm_notify(NULL, PM_POST_SUSPEND, NULL) == NOTIFY_DONE);
    resume_work(NULL);
    assert(h.phase == ACTIVE && h.replay.enabled && config_checks == 1);
    assert(system_barriers == 1 && h.owner.held && h.nvidia_ref);
}
static void test_actual_build_id_admission(void)
{
    reset();
    h.build_id_verified = false;
    new_module.state = 0; /* COMING is not a completely loaded instance. */
    assert(pin_nvidia_locked() == -ENODEV && !note_reads && !resolutions);
    new_module.state = MODULE_STATE_LIVE;
    new_module.name = "different_module";
    assert(pin_nvidia_locked() == -ENODEV && !note_reads && !resolutions);
    new_module.name = "nvidia";
    note_bytes[16] = 0xaa;
    assert(pin_nvidia_locked() == -ESTALE);
    assert(h.nvidia_ref && !h.build_id_verified && note_reads == 1 && !resolutions);
    assert(!strcmp(h.actual_build_id, "aa0102"));
    assert(start_guards() == -ESTALE && !resolutions);
    note_bytes[16] = 0;
    assert(!pin_nvidia_locked() && h.build_id_verified && note_reads == 2);
    assert(!start_guards() && resolutions > 0);
    /* Revalidation of retained ownership must read the note again, before
     * configuration/private calls, not trust the earlier successful check.
     */
    h.owner.held = h.owner.stack_ready = true;
    h.phase = WAITING;
    h.accepting = h.event_registered = h.legacy_safe = true;
    assert(!start_observer() && h.observer_registered);
    h.fine_verified = true;
    note_bytes[16] = 0xbb;
    {
        int previous = note_reads;
        resume_work(NULL);
        assert(note_reads == previous + 1 && !h.build_id_verified);
        assert(h.phase == QUIESCED && h.last_error == -ESTALE && !config_checks && h.fine_verified);
    }
    activate_capture();
    assert(h.phase == QUIESCED && !h.replay.enabled && h.last_error == -ESTALE);
    note_bytes[16] = 0;
    h.phase = WAITING;
    resume_work(NULL);
    assert(h.phase == ACTIVE && h.replay.enabled && h.build_id_verified);
    note_error = -ENOENT;
    assert(verify_nvidia_build_id() == -ENOENT && !h.build_id_verified);
    note_error = 0; note_size = 11;
    assert(verify_nvidia_build_id() == -EBADMSG && !h.build_id_verified);
    /* Retire one instance, then reject a different replacement descriptor
     * even though its LIVE module and required symbol names are available.
     */
    reset();
    h.nvidia_module = &old_module;
    h.self_ref = h.guards_registered = true;
    assert(module_notify(NULL, MODULE_STATE_GOING, &old_module) == NOTIFY_DONE);
    assert(!h.nvidia_module && !h.build_id_verified && h.phase == DETACHED);
    note_bytes[16] = 0xcc;
    assert(pin_nvidia_locked() == -ESTALE && note_reads == 1 && !resolutions);
    assert(start_guards() == -ESTALE && !resolutions);
}
static void test_actual_waiting_for_uuid(void)
{
    reset();
    h.nvidia_ref = true;
    h.owner_ops.get = new_get;
    assert(!hold_active());
    assert(get_gpu_locked() == -EAGAIN && !h.owner.held && !new_calls);
    release_active(false);
    gpu_info_text = "GPU UUID: unknown\n";
    assert(!hold_active());
    assert(get_gpu_locked() == -EINVAL && !h.owner.held && !new_calls);
    release_active(false);
    gpu_info_text = "GPU UUID: GPU-malformed\n";
    assert(!hold_active());
    assert(get_gpu_locked() == -EINVAL && !h.owner.held && !new_calls);
    release_active(false);
    gpu_info_text = "GPU UUID: GPU-00112233-4455-6677-8899-aabbccddeeff\n";
    assert(!hold_active());
    assert(!get_gpu_locked() && h.owner.held && h.uuid_valid && new_calls == 1);
    assert(!put_gpu());
    release_active(false);
    assert(!linux_refs);
}
static void test_actual_scope_resume(void)
{
    unsigned int removed;
    for (removed = 0; removed < 2; ++removed) {
        struct pci_dev second = { .vendor = PCI_VENDOR_ID_NVIDIA,
                                  .class = PCI_BASE_CLASS_DISPLAY << 16 };
        prepare_delivery(true);
        h.nvidia_module = &new_module;
        h.owner_ops.get = new_get;
        h.original_start = ordinary_start;
        h.self_ref = true;
        if (removed) {
            assert(bus_notify(NULL, BUS_NOTIFY_UNBIND_DRIVER, &pci.dev) == NOTIFY_DONE);
            pci.dev.driver = NULL;
            present = false;
        } else {
            inventory_ok = false;
            assert(bus_notify(NULL, BUS_NOTIFY_ADD_DEVICE, &second.dev) == NOTIFY_DONE);
        }
        assert(h.phase == UNAVAILABLE && h.target_unavailable && h.block_initialization);
        assert(!h.owner.held && !pending() && h.guards_registered);
        assert(request_resume() == 1 && h.phase == STARTING);
        assert(h.target_unavailable && h.block_initialization);
        {
            int previous = resolutions;
            resume_work(NULL);
            assert(h.phase == UNAVAILABLE && h.last_error == -ENODEV);
            assert(h.target_unavailable && h.block_initialization && !h.owner.held);
            assert(h.guards_registered && resolutions == previous);
        }
        h.starting_calls = 1;
        assert(guarded_start(NULL, NULL) == -EBUSY && !ordinary_starts);
        /* The target is eligible again but has not been initialized. It enters
         * WAITING and allows another client to initialize it.
         */
        inventory_ok = present = true;
        pci.dev.driver = &driver;
        note_error = -EAGAIN; /* A pre-admission error is not cold WAITING. */
        assert(request_resume() == 1);
        resume_work(NULL);
        assert(h.phase == UNAVAILABLE && h.block_initialization && h.target_unavailable);
        assert(!waiting_for_initializer(-EAGAIN));
        note_error = 0;
        effective_error = -EAGAIN;
        assert(request_resume() == 1 && h.target_unavailable && h.block_initialization);
        resume_work(NULL);
        assert(h.phase == WAITING && h.last_error == -EAGAIN);
        assert(!h.target_unavailable && !h.block_initialization && !h.owner.held);
        h.starting_calls = 1;
        assert(!guarded_start(NULL, NULL) && ordinary_starts == 1);
        resume_work(NULL);
        assert(h.phase == ACTIVE && h.replay.enabled && h.owner.held);
        assert(!h.target_unavailable && !h.block_initialization && !linux_refs);
        /* The observer was removed with the device reference and registered
         * again. A notification captured now is delivered and observed.
         */
        {
            int previous = actual_dispatches;
            h.original = original_callback;
            h.data = &token;
            nh_receive(&h.state, false);
            assert(!deliver_one(false) && !pending());
            assert(actual_dispatches == previous + 1 && !h.state.failures);
        }
    }
    /* A loss arriving after a successful scope check cannot be erased by
     * publishing the stale admission result, or by capture activation.
     */
    prepare_delivery(true);
    {
        u64 epoch;
        assert(!check_target_scope_locked(&epoch));
        mark_scope_unavailable();
        assert(admit_target_scope(epoch) == -ENODEV);
        assert(h.target_unavailable && h.block_initialization && !h.replay.enabled);
        activate_capture();
        assert(h.phase == QUIESCED && !h.replay.enabled);
        h.block_initialization = false; /* The loss marker independently refuses startup. */
        h.original_start = ordinary_start;
        h.starting_calls = 1;
        assert(guarded_start(NULL, NULL) == -EBUSY && !ordinary_starts);
    }
}
/* detach and resume, three times. Each detach unregisters the observer, and the
 * kernel leaves KPROBE_FLAG_DISABLED in its struct. Each resume has to register
 * a probe that is armed, or the next delivery is not observed.
 */
static void test_actual_observer_reattach(void)
{
    int round;
    prepare_delivery(true);
    h.nvidia_module = &new_module;
    h.owner_ops.get = new_get;
    h.self_ref = true;
    gpu_info_text = "GPU UUID: GPU-00112233-4455-6677-8899-aabbccddeeff\n";
    for (round = 0; round < 3; ++round) {
        assert(kernel_probe == &h.observer && kernel_probe_armed);
        assert(!(h.observer.kp.flags & KPROBE_FLAG_DISABLED));
        assert(!preflight() && !pending());
        assert(actual_dispatches == 2 * round + 1 && h.state.batches == (u64)(2 * round + 1));
        nh_receive(&h.state, true);
        assert(!quiesce_flush() && !h.owner.held && !h.observer_registered);
        assert(!kernel_probe && (h.observer.kp.flags & KPROBE_FLAG_DISABLED) && h.observer.kp.addr);
        assert(actual_dispatches == 2 * round + 2 && !pending());
        h.phase = GUARD_ONLY;
        assert(request_resume() == 1 && h.phase == STARTING);
        resume_work(NULL);
        assert(h.phase == ACTIVE && h.replay.enabled && h.owner.held && h.observer_registered);
        h.original = original_callback;
        h.data = &token;
        nh_receive(&h.state, false);
    }
    assert(kernel_probe == &h.observer && kernel_probe_armed);
    assert(!deliver_one(false) && !pending());
    assert(actual_dispatches == 7 && h.state.batches == 7 && !h.state.failures && !linux_refs);
    /* The kernel also refuses a struct that still has the resolved address. */
    stop_observer();
    assert(h.observer.kp.addr && h.observer.kp.symbol_name);
    assert(register_kretprobe(&h.observer) == -EINVAL && !kernel_probe);
    assert(!start_observer() && kernel_probe_armed);
    puts("PASS: after each detach and resume the observer is registered armed, and the next delivery is observed");
}
/* The PM core calls a PM callback of NVIDIA's driver, and ftrace runs the
 * hook's guard at the callback's entry. The guard does not redirect it.
 */
static int pm_call(nv_pm_callback callback, struct device *dev)
{
    struct ftrace_regs regs = { { (unsigned long)dev, 0, 0 }, (unsigned long)callback };
    guard_hook((unsigned long)callback, 2, NULL, &regs);
    assert(regs.ip == (unsigned long)callback);
    return callback(dev);
}
static void start_thaw_guard(void)
{
    reset();
    assert(!pin_nvidia_locked());
    assert(!start_guards() && h.guards_registered && h.guard_accepting);
    assert(h.thaw_ip == (unsigned long)nv_pmops_thaw && h.restore_ip == (unsigned long)nv_pmops_restore);
    assert(h.original_restore == nv_pmops_restore);
}
/* The PM notifiers of a hibernation: the hook's, which has the higher
 * priority, and then NVIDIA's, which suspends the GPU at PREPARE and calls
 * nvidia_resume at POST.
 */
static void hibernation_prepare(void)
{
    assert(pm_notify(NULL, PM_HIBERNATION_PREPARE, NULL) == NOTIFY_OK);
    assert(!nvidia_suspend(true));
}
static void hibernation_post(void)
{
    assert(pm_notify(NULL, PM_POST_HIBERNATION, NULL) == NOTIFY_DONE);
    assert(!nvidia_resume());
}
static void test_actual_thaw_settlement(void)
{
    struct device other = { 0 };
    struct nv_model image;
    int image_unsettled;
    unsigned int guarded;
    /* A hybrid sleep that wakes from its suspend. Without the guard, NVIDIA's
     * notifier leaves the GPU suspended, as on 2026-11-12, and a later
     * suspend does not repair that.
     */
    for (guarded = 0; guarded < 2; ++guarded) {
        start_thaw_guard();
        h.guard_accepting = guarded != 0;
        hibernation_prepare();
        assert(nv.suspended && !nv.count && nv.suspends == 1);
        assert(!pm_call(nv_pmops_freeze, &pci.dev) && nv.count == 1);
        assert(!pm_call(nv_pmops_thaw, &pci.dev) && nv.count == 1);
        assert(h.unsettled_thaws == (int)guarded);
        assert(!pm_call(nv_pmops_suspend, &pci.dev) && nv.count == 2);
        assert(!pm_call(nv_pmops_resume, &pci.dev) && nv.count == 1 && nv.suspended);
        hibernation_post();
        assert(!nv.count && !h.unsettled_thaws && h.thaw_restores == guarded && !h.thaw_failures);
        assert(nv.suspended == !guarded && nv.resumes == (int)guarded);
        if (!guarded) {
            assert(pm_notify(NULL, PM_SUSPEND_PREPARE, NULL) == NOTIFY_OK && !nvidia_suspend(true));
            assert(!pm_call(nv_pmops_suspend, &pci.dev) && !pm_call(nv_pmops_resume, &pci.dev));
            assert(pm_notify(NULL, PM_POST_SUSPEND, NULL) == NOTIFY_DONE && !nvidia_resume());
            assert(nv.suspended && !nv.count && !nv.resumes);
        }
    }
    /* A hibernation that resumes from its image. The image holds the state
     * from before the thaw, and NVIDIA's own restore takes the count off.
     */
    start_thaw_guard();
    hibernation_prepare();
    assert(!pm_call(nv_pmops_freeze, &pci.dev));
    image = nv;
    image_unsettled = h.unsettled_thaws;
    assert(!pm_call(nv_pmops_thaw, &pci.dev) && !pm_call(nv_pmops_poweroff, &pci.dev) && h.unsettled_thaws == 1);
    nv = image;
    h.unsettled_thaws = image_unsettled;
    assert(!pm_call(nv_pmops_restore, &pci.dev) && !nv.count && nv.suspended && !h.unsettled_thaws);
    hibernation_post();
    assert(!nv.suspended && nv.resumes == 1 && !h.thaw_restores);
    /* A hibernation in platform mode that is rolled back after the image was
     * written: poweroff, then restore. NVIDIA's restore takes the count off,
     * and NVIDIA's notifier resumes the GPU, as without the hook.
     */
    start_thaw_guard();
    hibernation_prepare();
    assert(!pm_call(nv_pmops_freeze, &pci.dev) && !pm_call(nv_pmops_thaw, &pci.dev) && h.unsettled_thaws == 1);
    assert(!pm_call(nv_pmops_poweroff, &pci.dev) && !pm_call(nv_pmops_restore, &pci.dev));
    assert(!nv.count && nv.suspended && !nv.resumes && !h.unsettled_thaws);
    hibernation_post();
    assert(!nv.suspended && nv.resumes == 1 && !h.thaw_restores);
    /* The same after a hybrid sleep whose suspend failed after this device
     * had suspended and resumed.
     */
    start_thaw_guard();
    hibernation_prepare();
    assert(!pm_call(nv_pmops_freeze, &pci.dev) && !pm_call(nv_pmops_thaw, &pci.dev));
    assert(!pm_call(nv_pmops_suspend, &pci.dev) && !pm_call(nv_pmops_resume, &pci.dev) && nv.count == 1);
    assert(!pm_call(nv_pmops_poweroff, &pci.dev) && !pm_call(nv_pmops_restore, &pci.dev) && !nv.count);
    assert(nv.suspended && !nv.resumes);
    hibernation_post();
    assert(!nv.suspended && nv.resumes == 1 && !h.thaw_restores);
    /* A failed image write, a snapshot that fails after it started, and
     * hibernate_quiet_exec end with the thaw.
     */
    start_thaw_guard();
    hibernation_prepare();
    assert(!pm_call(nv_pmops_freeze, &pci.dev) && !pm_call(nv_pmops_thaw, &pci.dev));
    hibernation_post();
    assert(!nv.suspended && nv.resumes == 1 && !nv.count && h.thaw_restores == 1);
    /* An earlier failure, such as another device's failed freeze, ends with
     * the restore callback.
     */
    start_thaw_guard();
    hibernation_prepare();
    assert(!pm_call(nv_pmops_freeze, &pci.dev) && !pm_call(nv_pmops_restore, &pci.dev) && !nv.count);
    hibernation_post();
    assert(!nv.suspended && nv.resumes == 1 && !h.thaw_restores);
    /* Two snapshots between one PREPARE and one POST, as /dev/snapshot allows. */
    start_thaw_guard();
    hibernation_prepare();
    assert(!pm_call(nv_pmops_freeze, &pci.dev) && !pm_call(nv_pmops_thaw, &pci.dev));
    assert(!pm_call(nv_pmops_freeze, &pci.dev) && !pm_call(nv_pmops_thaw, &pci.dev));
    assert(nv.count == 2 && h.unsettled_thaws == 2);
    hibernation_post();
    assert(!nv.suspended && nv.resumes == 1 && !nv.count && h.thaw_restores == 2);
    /* A plain suspend does not reach the thaw. */
    start_thaw_guard();
    assert(pm_notify(NULL, PM_SUSPEND_PREPARE, NULL) == NOTIFY_OK && !nvidia_suspend(true));
    assert(!pm_call(nv_pmops_suspend, &pci.dev) && !pm_call(nv_pmops_resume, &pci.dev));
    assert(pm_notify(NULL, PM_POST_SUSPEND, NULL) == NOTIFY_DONE && !nvidia_resume());
    assert(!nv.suspended && nv.resumes == 1 && !h.thaw_restores && !h.unsettled_thaws);
    /* An uninitialized GPU: NVIDIA's functions leave it as it is, also when
     * the hook runs the restore callback.
     */
    start_thaw_guard();
    nv.uninitialized = true;
    hibernation_prepare();
    assert(!pm_call(nv_pmops_freeze, &pci.dev) && !pm_call(nv_pmops_thaw, &pci.dev) && h.unsettled_thaws == 1);
    hibernation_post();
    assert(!nv.suspended && !nv.suspends && !nv.resumes && !nv.count && h.thaw_restores == 1);
    /* The freeze of a GPU that the notifier has not suspended fails, and the
     * PM core does not call the thaw of a device whose freeze failed.
     */
    start_thaw_guard();
    assert(pm_call(nv_pmops_freeze, &pci.dev) == -EIO && !nv.suspended && !nv.count && !h.unsettled_thaws);
    /* Another device's callbacks and calls from the hook itself do not count,
     * and a restore without a thaw before it leaves the count at zero.
     */
    start_thaw_guard();
    assert(!pm_call(nv_pmops_thaw, &other) && !h.unsettled_thaws);
    caller_in_hook = true;
    assert(!pm_call(nv_pmops_thaw, &pci.dev) && !h.unsettled_thaws);
    caller_in_hook = false;
    assert(!pm_call(nv_pmops_restore, &pci.dev) && !h.unsettled_thaws);
    /* A failed restore callback is counted and recorded. */
    start_thaw_guard();
    hibernation_prepare();
    assert(!pm_call(nv_pmops_freeze, &pci.dev) && !pm_call(nv_pmops_thaw, &pci.dev));
    restore_error = -EIO;
    assert(pm_notify(NULL, PM_POST_HIBERNATION, NULL) == NOTIFY_DONE);
    assert(h.thaw_restores == 1 && h.thaw_failures == 1 && h.last_error == -EIO && !h.unsettled_thaws);
    /* Without NVIDIA's driver on the device, the hook does not call it. */
    start_thaw_guard();
    hibernation_prepare();
    assert(!pm_call(nv_pmops_freeze, &pci.dev) && !pm_call(nv_pmops_thaw, &pci.dev));
    pci.dev.driver = NULL;
    assert(pm_notify(NULL, PM_POST_HIBERNATION, NULL) == NOTIFY_DONE);
    assert(!h.thaw_restores && !h.unsettled_thaws && nv.count == 1);
    /* A new hibernation starts its count at zero. */
    start_thaw_guard();
    h.unsettled_thaws = 3;
    hibernation_prepare();
    assert(!h.unsettled_thaws);
    /* A build that folds thaw into poweroff, or restore into resume, is refused. */
    for (guarded = 0; guarded < 2; ++guarded) {
        reset();
        assert(!pin_nvidia_locked());
        folded_thaw = guarded == 0;
        folded_restore = guarded != 0;
        assert(start_guards() == -EOPNOTSUPP && !h.guards_registered && !h.guard_accepting);
    }
    puts("PASS: the hook takes the leftover off NVIDIA's suspend count after a hybrid sleep's wake, a hibernation that ends with the thaw, and two snapshots, and leaves a resume from the image, a platform rollback, an earlier failure and a plain suspend to NVIDIA; without the guard the hybrid sleep's wake leaves the GPU suspended");
}
static void test_actual_internal_classification(void)
{
    unsigned int node_index, reason;
    reset();
    linux_active = false; present = true; /* Config is inaccessible until deliberate acquisition. */
    assert(pci.dev.removable == DEVICE_REMOVABLE_NOT_SUPPORTED);
    assert(endpoint_acpi.flags.removable && endpoint_acpi.flags.ejectable && root_port.is_hotplug_bridge);
    assert(pci.pcie_type == PCI_EXP_TYPE_LEG_END);
    assert(!supported_internal_path(&pci) && !bridge_config_reads);
    assert(!find_gpu() && pci_refs == 1 && h.pci == &pci);
    pci_dev_put(h.pci);
    {
        u64 epoch;
        assert(!check_target_scope_locked(&epoch) && !endpoint_config_reads);
    }
    reset();
    gpu_info_text = "GPU UUID: GPU-00112233-4455-6677-8899-aabbccddeeff\n";
    assert(!linux_active && !endpoint_config_reads);
    assert(!prepare_open_locked() && h.owner.held && linux_active && endpoint_config_reads == 1);
    assert(!put_gpu());
    release_active(false);
    for (node_index = 0; node_index < 2; ++node_index)
    for (reason = 0; reason < 9; ++reason) {
        struct pci_dev *node;
        reset();
        node = node_index ? &root_port : &pci;
        switch (reason) {
        case 0: node->dev.removable = DEVICE_REMOVABLE; break;
        case 1: node->dev.removable = DEVICE_REMOVABLE_UNKNOWN; break;
        case 2: node->dev.companion = NULL; break;
        case 3: node->is_thunderbolt = true; break;
        case 4: node->external_facing = true; break;
        case 5: node->untrusted = true; break;
        case 6: node->pcie = false; break;
        case 7: node->dev.registered = false; break;
        case 8: node->disconnected = true; break;
        }
        assert(supported_internal_path(&pci) == (reason >= 7 ? -ENODEV : -EOPNOTSUPP));
        assert(find_gpu() < 0 && !pci_refs);
    }
    reset(); dmi_vendor = "other";
    assert(supported_internal_path(&pci) == -EOPNOTSUPP);
    assert(strstr(last_error_message, "vendor=\"other\"") && strstr(last_error_message, "product=\"83FD\""));
    reset(); dmi_vendor = NULL;
    assert(supported_internal_path(&pci) == -EOPNOTSUPP && strstr(last_error_message, "unavailable"));
    reset(); dmi_product = "different Lenovo model";
    assert(supported_internal_path(&pci) == -EOPNOTSUPP);
    reset(); dmi_version = "another Legion";
    assert(supported_internal_path(&pci) == -EOPNOTSUPP);
    reset(); root_port.device = 0x15d3; /* A TB bridge cannot stand in for CPU PEG. */
    assert(supported_internal_path(&pci) == -EOPNOTSUPP);
    assert(strstr(last_error_message, "10de:2860") && strstr(last_error_message, "8086:15d3"));
    reset(); root_port.vendor = 0x1022;
    assert(supported_internal_path(&pci) == -EOPNOTSUPP);
    reset(); pci.device = 0x2684;
    assert(supported_internal_path(&pci) == -EOPNOTSUPP);
    reset(); root_port.pcie_type = PCI_EXP_TYPE_DOWNSTREAM;
    assert(supported_internal_path(&pci) == -EOPNOTSUPP);
    reset(); endpoint_acpi.parent = NULL;
    assert(supported_internal_path(&pci) == -EOPNOTSUPP);
    reset(); pci.upstream = NULL;
    assert(supported_internal_path(&pci) == -EOPNOTSUPP);
    reset(); pci.dev.removable = root_port.dev.removable = DEVICE_FIXED;
    assert(!supported_internal_path(&pci));
    reset(); pci.pcie_type = PCI_EXP_TYPE_ENDPOINT;
    assert(!supported_internal_path(&pci));
    reset();
    {
        struct pci_dev middle = root_port;
        middle.pcie_type = PCI_EXP_TYPE_UPSTREAM;
        middle.upstream = &root_port;
        pci.upstream = &middle;
        assert(supported_internal_path(&pci) == -EOPNOTSUPP);
    }
    puts("PASS: the supported Legion path, with its legacy endpoint, ACPI eject methods and hotplug-capable port, is accepted without a config read; other platforms, external paths and removable or unknown classifications are refused");
}

int main(void)
{
    test_actual_drain();
    test_disabled_handlers_without_module();
    test_actual_restore();
    test_actual_retirement();
    test_actual_two_state_delivery();
    test_actual_pm_admission();
    test_actual_build_id_admission();
    test_actual_waiting_for_uuid();
    test_actual_scope_resume();
    test_actual_observer_reattach();
    test_actual_thaw_settlement();
    test_actual_internal_classification();
    puts("PASS: target loss blocks resume; an eligible uninitialized GPU waits; recovery rechecks concurrent loss");
    puts("PASS: lifecycle functions handle restoration, failed unregistration, driver replacement, power-reference recovery, system PM and build-ID checks");
    return 0;
}
'''

# Each mutation puts a known defect into one production function. The test
# built from it has to stop at an assertion.
MUTATIONS = {
    # Clearing NVIDIA's addresses before the redirected calls have finished.
    # A settle step that does not run NVIDIA's restore for the thaws that no
    # restore followed, which leaves NVIDIA's count one too high.
    'unsettled-thaws': ('settle_thaws', 'ret = h.original_restore(&h.pci->dev);', 'ret = 0;'),
    'early-clearing': ('module_notify', 'drain_disabled_redirects();',
                       '{ invalidate_nvidia_symbols(); drain_disabled_redirects(); }'),
    # Version 0.1.1: the kretprobe is built once, and only kp.addr is cleared
    # before a later registration, so KPROBE_FLAG_DISABLED stays set.
    'stale-observer': ('start_observer', 'h.observer = (struct kretprobe){',
                       'h.observer.kp.addr = NULL;\n\tif (!h.observer.kp.symbol_name)\n\t\th.observer = (struct kretprobe){'),
}


def declarations(mutation=None):
    result = []
    for result_type, name, args in FUNCTIONS:
        original = body(name)
        if mutation and name == mutation[0]:
            assert original.count(mutation[1]) == 1, mutation
            original = original.replace(mutation[1], mutation[2])
        compiled_name = 'invalidate_nvidia_symbols_impl' if name == 'invalidate_nvidia_symbols' else name
        result.append(f'static {result_type} {compiled_name}({args})\n{original}\n')
        if name == 'invalidate_nvidia_symbols':
            result.append(r"""
static void invalidate_nvidia_symbols(void)
{
    if (h.guards_registered || h.event_registered)
        assert(drain_complete && joined_work && graces >= 2 && wait_mask == 3);
    assert(!h.starting_calls && !h.opening_calls && !h.shutdown_calls && !h.redirected);
    assert_old_symbols();
    expect_old_symbols = false;
    invalidate_nvidia_symbols_impl();
    invalidations++;
    guard_hook(1, 2, NULL, NULL);
    event_hook(1, 2, NULL, NULL);
    assert(!within_calls && !redirects);
}
""")
    return '\n'.join(result)


with tempfile.TemporaryDirectory(prefix='nvpcf-production-transitions-') as tmp:
    root = Path(tmp)
    for label in (None, *MUTATIONS):
        source = root / f'{label or "transitions"}.c'
        binary = root / (label or 'transitions')
        source.write_text(PREFIX + declarations(MUTATIONS.get(label)) + TESTS)
        command = ['cc', '-std=gnu11', '-O2', '-Wall', '-Wextra', '-Werror',
                   '-Wno-unused-parameter', '-Wno-cast-function-type', '-I', str(ROOT)]
        if label:
            command.append('-DNEGATIVE_ORDER_TEST')
        subprocess.run(command + [str(source), '-o', str(binary)], check=True)
        execution = subprocess.run([str(binary)], check=False,
                                   stdout=subprocess.DEVNULL if label else None)
        assert execution.returncode == (77 if label else 0), (label, execution.returncode)
    print('PASS: redirected calls finish before NVIDIA pointers are cleared; the test rejects early clearing')
    print('PASS: the test rejects an observer that is registered again with the flags of its last unregistration')
    print("PASS: the test rejects a PM notifier that leaves NVIDIA's suspend count as the thaw left it")
