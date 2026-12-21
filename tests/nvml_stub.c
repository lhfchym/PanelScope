// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

/* Test-only Linux NVML subset. Omit the compute v3 symbol to test fallback. */
#include <string.h>
typedef unsigned int u32;
typedef unsigned long long u64;
int nvmlInitWithFlags(u32 flags) { return 0; }
int nvmlShutdown(void) { return 0; }
int nvmlDeviceGetCount_v2(u32 *n) { *n=2; return 0; }
int nvmlDeviceGetHandleByIndex_v2(u32 i, void **handle) { *handle=(void*)(long)(i+1);return 0; }
struct pci { char old[16]; u32 domain,bus,device,id,subsystem; char current[32]; };
int nvmlDeviceGetPciInfo_v3(void *h, struct pci *out) {
  strcpy(out->current, (long)h==1?"00000000:01:00.0":"00000000:0A:00.0"); return 0;
}
int nvmlDeviceGetName(void *h,char *buf,u32 n) { strncpy(buf,"Virtual NVML",n);return 0; }
int nvmlDeviceGetMemoryInfo(void *h, u64 *p) {p[0]=8192;p[1]=6144;p[2]=2048;return 0;}
int nvmlDeviceGetUtilizationRates(void *h,u32 *p){p[0]=57;p[1]=15;return 0;}
int nvmlDeviceGetClockInfo(void *h,u32 k,u32 *p){*p=k==0?1420:7200;return 0;}
int nvmlDeviceGetTemperature(void *h,u32 k,u32 *p){*p=54;return 0;}
int nvmlDeviceGetPowerUsage(void *h,u32 *p){*p=65200;return 0;}
int nvmlDeviceGetEncoderUtilization(void *h,u32 *p,u32 *t){*p=13;*t=1000000;return 0;}
struct process { u32 pid; u64 used; u32 gpu,compute; };
int nvmlDeviceGetGraphicsRunningProcesses_v3(void *h,u32 *n,struct process *r) {
 *n=1;if(!r)return 7;r->pid=67;r->used=2000;return 0;
}
struct busy {u32 pid; u64 ts; u32 sm,mem,enc,dec;};
int nvmlDeviceGetProcessUtilization(void *h,struct busy *p,u32 *n,u64 ts) {
 *n=1;if(!p)return 7;p->pid=67;p->ts=ts+1500000;p->sm=18;p->enc=25;return 0;
}
int nvmlDeviceGetComputeRunningProcesses_v2(void *h, u32 *n, struct process *r) {
    *n=1; if (!r) return 7; r->pid=88; r->used=340; return 0;
}
