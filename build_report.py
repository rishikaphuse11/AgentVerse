from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFont
import os

ROOT=r'C:\Users\RISHIKA\Downloads\aiharnessporject-main (1)'
OUT=os.path.join(ROOT,'ContainerOS_Case_Study.docx')

def makefig(name,title,labels,note=''):
 im=Image.new('RGB',(1500,380),'white'); d=ImageDraw.Draw(im)
 try: f=ImageFont.truetype('arial.ttf',23); h=ImageFont.truetype('arial.ttf',26)
 except: f=h=ImageFont.load_default()
 d.text((750,15),title,font=h,fill='black',anchor='mt')
 gap=18; x0=30; bw=(1440-gap*(len(labels)-1))//len(labels); y=120; hh=105
 for i,label in enumerate(labels):
  x=x0+i*(bw+gap); d.rounded_rectangle((x,y,x+bw,y+hh),radius=12,outline='black',width=3,fill='#f1f1f1' if i%2==0 else 'white')
  words=label.split(); lines=[]; line=''
  for w in words:
   t=(line+' '+w).strip()
   if d.textbbox((0,0),t,font=f)[2]>bw-20 and line: lines.append(line); line=w
   else: line=t
  if line: lines.append(line)
  yy=y+hh//2-14*len(lines)
  for ln in lines: d.text((x+bw//2,yy),ln,font=f,fill='black',anchor='mt'); yy+=29
  if i<len(labels)-1:
   x1=x+bw+2; x2=x+bw+gap-3; cy=y+hh//2
   d.line((x1,cy,x2,cy),fill='black',width=3); d.polygon([(x2,cy),(x2-10,cy-7),(x2-10,cy+7)],fill='black')
 if note: d.text((750,280),note,font=f,fill='black',anchor='mt')
 path=os.path.join(ROOT,name); im.save(path); return path

figs=[
 makefig('fig_arch.png','ContainerOS architecture',['Hardware','Host Linux kernel','Namespaces and cgroups','Container runtime','Applications'],'The workload shares the host kernel; its view and permitted resources are restricted.'),
 makefig('fig_security.png','Layered container isolation',['Namespaces','Resource controls','Capabilities and seccomp','Security policy','Workload'],'Controls complement one another; no single mechanism provides complete isolation.'),
 makefig('fig_lifecycle.png','Typical container lifecycle',['Image selected','Policy checked','Environment created','Process starts','Health monitored']),
 makefig('fig_stack.png','Deployment stack',['Build image','Registry','Orchestrator','Node runtime','Kernel and hardware'])
]

chapters=[
('1. Introduction',[
('Why operating systems matter','An operating system coordinates processors, memory, storage, devices, and processes. Container technology changes how applications are packaged and isolated, but it does not remove the operating system. In the common Linux model, the host kernel remains responsible for low-level work. A container gives selected processes a controlled environment assembled from kernel features and user-space tools. This explains both the efficiency and the security properties of containers: an application can be packaged separately while the kernel is shared.'),
('What ContainerOS means here','“ContainerOS” can mean a small operating environment built to host containers, or it can describe the OS-level container stack more generally. This report uses the broader meaning because container capability usually comes from a Linux kernel, a service layer, a runtime, and management tools. The analysis is about the complete operating environment, not a claim that one distribution defines the field. The distinction matters when comparing container hosts with desktop operating systems and virtual machines.'),
('Scope','The report follows the assignment format and explains each mechanism in accessible language. Primary research on cluster management and sandboxed execution is used alongside official kernel documentation. The goal is to show how components fit together, not to claim that every deployment uses identical tools or settings. Actual behavior depends on kernel version, runtime, configuration, workload, and operator policy.')]),
('2. History and Evolution',[
('From time sharing to isolation','Operating systems have long needed to let multiple users and programs share a machine without allowing each program to control the others. Unix introduced a compact process model and tools such as chroot, which changes a process’s apparent filesystem root. Chroot helped restrict a view, but it was never a complete security boundary. Later resource-control and isolation features addressed the limits of these early techniques.'),
('Linux containers take shape','Linux developed container mechanisms incrementally. Namespaces began separating views of system resources, while control groups, or cgroups, organized processes and managed resource usage. Linux Containers combined these primitives into a practical environment. This is why containers are called operating-system-level virtualization: they create separated user-space environments while relying on a shared kernel instead of booting a guest kernel for every instance.'),
('Packaging and orchestration','Docker made image packaging and container workflows accessible to application teams. Its impact came from a usable toolchain and distribution model around images, registries, and runtimes rather than a replacement kernel. As deployments spread, orchestration became necessary. Borg research describes placement, resource sharing, and recovery at scale (Verma et al.); Kubernetes popularized a declarative model in which a control plane works toward a desired state (Burns et al.). The field grew from local process isolation into a distributed operations model.')]),
('3. System Architecture',[
('Layers','A typical container environment has hardware, a host kernel, isolation and resource controls, a runtime, and applications. Hardware supplies compute, memory, storage, and networking. The kernel owns privileged access. Namespaces and cgroups shape a process group’s view and resource budget. A runtime configures those features and starts the process. Higher-level tools build images, distribute them, and coordinate deployments.'),
('Images and running containers','An image is a read-only template containing an application and its user-space dependencies. A container is a running process environment created from an image plus configuration such as environment variables, mounts, and resource limits. Image layers can be reused, reducing repeated downloads and storage. The image does not normally contain its own Linux kernel, so a Linux container needs a compatible Linux kernel on the host or an intermediate virtual machine.'),
('Control and data planes','On one machine, an operator can invoke a runtime directly. In a cluster, a control plane accepts workload descriptions, chooses nodes, and monitors state. Node agents ask local runtimes to create or stop containers. The control plane coordinates placement; the kernel performs process isolation and scheduling. Borg research highlights admission control, task packing, and recovery as key operational concerns (Verma et al.).')]),
('4. Kernel Architecture',[
('Shared-kernel model','In the common Linux model, each container process enters the same host kernel through system calls. Isolation comes from presenting different resource views and controlling access, not from giving every container a separate kernel. This avoids the memory and boot cost of multiple guest kernels. It also means a kernel vulnerability can have consequences beyond one workload. Efficiency is high, but security depends on kernel correctness and configuration.'),
('Namespaces and cgroups','Namespaces isolate views such as process identifiers, mount points, network interfaces, hostnames, and user identifiers. Cgroups organize processes hierarchically and distribute or cap resources such as CPU and memory. The Linux cgroup v2 documentation describes a unified hierarchy in which child groups cannot override limits imposed higher in the tree (Linux Kernel Documentation, “Control Group v2”). A namespace can hide a view without limiting consumption; a cgroup can limit consumption without making a resource invisible.'),
('Kernel and user space','Runtimes and management tools operate in user space, requesting kernel features through system calls and configuration interfaces. Capabilities split root powers into narrower privileges, seccomp filters restrict system calls, and Linux Security Modules apply mandatory rules. These controls work best as layers because no one layer handles every threat. Figure 1 maps the main components.')]),
('5. Process and Thread Management',[
('Normal processes in a restricted context','A container does not require a special executable. Its workload consists of ordinary processes and threads. What changes is the context: namespace membership, cgroup membership, credentials, mounts, and security policy shape process behavior. The initial process commonly acts as the container’s main process. When it exits, the runtime usually marks the container as stopped, even though the image remains available.'),
('Process identifiers and lifecycle','A PID namespace can give processes a container-specific view of identifiers. A process may see itself as PID 1 inside the container but have another PID on the host. PID 1 has special responsibilities: it should reap orphaned children and handle signals. Poor signal handling can delay shutdown or leave processes behind. A reliable image uses a suitable init process when the application does not manage these tasks itself.'),
('Threads and observability','Threads share many resources and are scheduled by the host kernel. Isolation does not remove deadlocks, races, or application crashes. Operators send termination signals for graceful shutdown, then may force a stop after a deadline. Monitoring should distinguish container identifiers, host PIDs, and application requests. Without that mapping, a team may see a busy node without knowing which workload caused it.')]),
('6. CPU Scheduling',[
('Sharing processor time','The host scheduler chooses which runnable threads execute on available cores. A container does not own a processor because it has a CPU setting. That setting expresses a limit, weight, or reservation implemented through cgroups. A quota caps CPU time over a period; a weight influences relative access when groups compete. A limit set too low can throttle a latency-sensitive service even when a node seems healthy.'),
('Cluster placement','A cluster scheduler chooses a node based on declared requests, capacity, constraints, and policy. Its decision is only as good as the estimates it receives. Understated requests create contention; overly cautious requests leave machines underused. Borg illustrates how admission control, task packing, and controlled overcommitment can improve utilization while preserving service goals (Verma et al.). These are operational trade-offs that require workload knowledge and monitoring.'),
('Tuning from evidence','CPU tuning should begin with measurements of requested CPU, actual use, throttling, response time, and queue length. A batch job may tolerate a lower weight; an interactive API may need predictable latency. Pinning can help some high-performance workloads but reduces scheduling flexibility. The right policy depends on workload behavior and should be revisited as traffic changes.')]),
('7. Memory Management',[
('Shared physical memory','All containers on a host use physical memory managed by the same kernel. Memory cgroups account for and restrict memory charged to a group. If a group exceeds its limit, the kernel may reclaim memory or invoke an out-of-memory response that kills processes. Limits protect the host from unbounded consumption but can terminate an application if set below its real peak. Monitoring should include working set, cache, and allocation spikes.'),
('Address spaces and cache','Each process has its own virtual address space. The kernel maps virtual pages to physical memory and may share read-only pages. Filesystem page cache is also a major part of use; cache is not automatically wasted because the kernel can reclaim it when needed. Container memory figures depend on accounting rules, kernel versions, and cgroup configuration, so comparisons should use consistent measurements.'),
('Preventing memory failures','Resource requests help avoid placing too many memory-heavy workloads on one node. Hard limits provide a backstop, while trend alerts give time to respond. A reasonable limit reflects measured peaks plus a safety margin, not a guess based on averages. Teams should test what happens at the limit: restart, graceful degradation, load shedding, or loss of in-memory state. Memory control is part of reliability, not just a platform setting.')]),
('8. File System Support',[
('Layered images','Container images often use layered filesystems. Lower read-only layers provide application files; a writable layer records runtime changes. Reusing lower layers saves space and speeds distribution. The writable layer is generally temporary, not durable business storage. If a container is removed, that layer may disappear. Applications needing persistence should use an explicitly managed volume or external storage.'),
('Mount boundaries','A mount namespace gives a process a separate view of mounted filesystems. A runtime assembles a root filesystem, can mount selected paths read-only, and exposes only chosen volumes. A badly configured bind mount can reintroduce host access, especially when a sensitive host directory is exposed. A read-only root filesystem, when practical, reduces unexpected writes and improves repeatability.'),
('Image integrity','Images may contain libraries and tools inherited from a base image. A vulnerability in a rarely used package can still matter. Teams should use trusted bases, track provenance, scan dependencies, and rebuild when fixes arrive. Signing and digest pinning help ensure the deployed image matches the reviewed image. A small image reduces attack surface but is not automatically secure.')]),
('9. Storage and Device Management',[
('Persistent volumes','A container often lives for less time than the data it processes. Databases, uploads, and user files must survive restarts and rescheduling. Persistent volumes separate storage from a container’s writable layer. Storage may be local disk, network filesystem, block storage, or object storage; each choice affects latency, durability, portability, and failure behavior. Applications should document consistency and recovery assumptions.'),
('Devices and privilege','A container interacts with devices only when the host and runtime expose them. General workloads rarely need broad device access. Specialized workloads such as machine-learning jobs may need accelerators, which should be allocated explicitly and monitored. Device pass-through can reduce portability because nodes need matching hardware and drivers.'),
('Capacity management','Storage planning includes image caches, writable layers, logs, temporary files, and volumes. A node can run out of disk while CPU and memory look fine. Image garbage collection reclaims unused layers, but should not remove artifacts needed for rollback or investigation. Define retention and logging destinations, then test cleanup behavior. A full filesystem can prevent new containers from starting and affect other services.')]),
('10. Security Features',[
('Defense in depth','Container security combines namespaces, cgroups, capabilities, seccomp, and mandatory access-control systems such as SELinux or AppArmor. Running as a non-root user further reduces impact. These controls are strongest when configured as a coherent policy and weakest when operators assume the word “container” guarantees safety.'),
('Threat boundaries','Threat modeling should distinguish application bugs, malicious workloads, and a compromised host or runtime. A kernel escape may cross the shared boundary. Untrusted code may justify stronger isolation, such as a sandbox or virtual machine. gVisor places a user-space kernel layer between workloads and the host, narrowing the host system-call interface (Young et al.). Such approaches add complexity and may affect compatibility or performance.'),
('Identity and supply chain','Security also depends on who can build and deploy images. Access controls should limit who can publish or run privileged workloads. Secrets belong in controlled delivery systems, not in image layers or source code. Logs and audit events support investigations; patching the host kernel and runtime addresses vulnerabilities in the shared platform. Figure 2 shows why security is layered.')]),
('11. Networking Support',[
('Network namespaces','A network namespace can provide its own interfaces, routes, firewall context, and statistics. A virtual Ethernet pair can connect it to a host bridge or overlay. The host forwards traffic according to policy. This separates application networking from physical networking, but does not provide encryption or correct access control by itself.'),
('Discovery and load balancing','In a cluster, applications may move or restart with new addresses. Service discovery gives clients a stable name; load balancing distributes requests across healthy instances. Kubernetes uses declarative resources and controllers to reconcile desired and observed state (Burns et al.). Networking integrations implement packet paths, so behavior varies by configuration. Teams must understand DNS, policy, ingress, and external routing together.'),
('Policy and troubleshooting','Network policies limit which workloads communicate, reducing lateral movement after compromise. They should be explicit and tested. Troubleshooting spans application ports, container interfaces, host routes, firewalls, overlays, DNS, and load balancers. Consistent names and diagrams help identify where traffic stops. Diagnostic access should be controlled because host captures can reveal sensitive metadata.')]),
('12. Virtualization and Container Support',[
('Containers and VMs','A virtual machine presents virtual hardware to a guest OS, which boots its own kernel. A container usually shares the host kernel and isolates processes. VM isolation can suit some threat models, though it adds overhead. Containers favor quick startup and high density; VMs provide kernel flexibility and a more independent OS. Choose based on trust, compatibility, performance, and operations.'),
('Hybrid isolation','Platforms can combine models: containers may run inside lightweight VMs, or sandbox runtimes may mediate system calls. This can improve separation for untrusted workloads while retaining image and orchestration workflows. The trade-off is added complexity in boot paths, kernel versions, accounting, debugging, and device access. Evaluate with real workloads and threats.'),
('Container-focused operating systems','A container host must expose kernel features needed by runtimes and provide a maintainable host update path. Minimal systems reduce host software and package drift; general-purpose Linux systems offer familiar administration and broad support. Both can work. The important questions are how updates are applied, how rollback works, and how operators recover from failed changes.')]),
('13. Advantages',[
('Resource efficiency','Containers share a kernel, avoiding a guest OS for every workload. This can reduce boot time and memory overhead, making it practical to run many small services on one machine. Shared image layers reduce repeated distribution costs. Benefits are strongest for workloads compatible with the host kernel; containerization does not make inefficient software efficient by itself.'),
('Portability','An image packages an application with a defined user-space environment and reduces surprises from differing libraries. Portability is conditional: CPU architecture, kernel features, external services, volumes, and secrets still matter. Teams should version image and configuration together. That makes releases more reproducible and rollback easier.'),
('Automation','Orchestrators describe replicas, resources, health checks, and update strategies. Controllers can restart failed workloads and replace instances during maintenance. Borg and Kubernetes show the value of scheduling and automated recovery (Verma et al.; Burns et al.). Automation still depends on sound policies: bad health checks can create restart loops, and unsafe rollouts can multiply an outage.')]),
('14. Limitations',[
('Shared-kernel risk','A shared kernel is an efficiency advantage and a security limitation. A kernel vulnerability may affect the host or neighboring workloads. Privileged containers, host mounts, and excessive capabilities weaken boundaries. Kernel updates matter to every workload on a node. Where tenants do not trust one another, consider stronger isolation and plan for host compromise.'),
('Operational complexity','Container platforms add images, registries, runtimes, clusters, policies, monitoring, and networking. Teams may move quickly, then discover that the system is hard to understand during incidents. Abstraction does not remove local failure behavior. Training, runbooks, and clear ownership matter. A small organization may be better served by simpler deployment than by an orchestration system it cannot operate.'),
('State and compatibility','Applications still need durable storage, backups, and recovery. Observability is harder when workloads are short-lived and move between nodes. Kernel-dependent behavior varies, and images built for one architecture may not work elsewhere. These limits require explicit design: stable storage, centralized logs, compatible images, and tested upgrades.')]),
('15. Real-world Applications',[
('Web services','Web systems may split front ends, APIs, workers, and databases into independently scaled components. Containers package each component. A stateless API can be replicated; a database needs durable storage and recovery. Boundaries should reflect scaling and ownership, not split every module into a service. Too much fragmentation increases network calls and operational effort.'),
('Development and CI','Build systems run tests in reproducible environments. Using the same image in development and production reduces configuration drift. Build isolation is not absolute: privileged jobs, mounted credentials, and shared caches can create risks. CI should use short-lived workers and traceable artifacts. Containers are also useful in teaching because they give students a known software environment.'),
('Edge and research','At the edge, a small container host can update services without replacing a full device image, though connectivity and storage are constraints. Researchers use containers to preserve software environments. Batch computing uses resource limits to share clusters. Each setting needs workload-specific planning: limited memory at edge, reproducible but maintained research images, and device-aware batch scheduling.')]),
('16. Comparison with Similar Operating Systems',[
('General-purpose and minimal hosts','A general-purpose Linux distribution offers broad packages and familiar administration. A minimal container host reduces host complexity and may support image-based updates. General systems are convenient for varied workloads; minimal systems can reduce drift and simplify recovery. Neither is automatically more secure. Compare updates, rollback, host access, kernel configuration, and diagnostic tools.'),
('Containers and virtual machines','Containers package user space while sharing a kernel; VMs virtualize hardware and boot a guest kernel. Containers usually favor density and startup speed. VMs favor kernel independence and a distinct guest boundary. Hybrid designs blur the line. Compare startup, memory, throughput, isolation, management, and recovery for the actual workload rather than relying on slogans.'),
('Orchestrators','Borg and Kubernetes both manage workloads across clusters, but reflect different histories and interfaces. Borg offers research lessons from Google’s internal large-scale operations (Verma et al.). Kubernetes provides an extensible declarative model and broad ecosystem (Burns et al.). Neither replaces the host OS. Choose based on skills, integration, reliability needs, and cost.')]),
('17. Recent Developments',[
('Cgroup v2','The unified cgroup v2 hierarchy aims to make resource management more consistent than legacy multiple hierarchies. Its documentation describes hierarchical control and delegation boundaries (Linux Kernel Documentation, “Control Group v2”). Migration can be difficult when older tools expect v1, so runtime and distribution support should be checked before production changes.'),
('Safer runtimes','Sandboxed runtimes are gaining attention for workloads that need stronger isolation. gVisor mediates Linux behavior in user space, while VM-based designs place a guest kernel between workload and host. Research explores compatibility, performance, and host-interface trade-offs (Young et al.). No design removes patching or threat modeling; each changes what is trusted.'),
('Supply-chain policy','Operators increasingly track who built an image, its source revision, and whether dependencies were reviewed. Admission policies can reject images that fail requirements. These controls improve traceability when applied consistently. They should explain failures and offer a remediation path, or teams may work around them.')]),
('18. Operational Case Study',[
('Scenario','Consider an online service with a public API, background workers, and a data store. Traffic varies, and the service should remain available during updates. The team wants reproducible releases and fast recovery but has limited operations staff. This scenario is illustrative; it demonstrates design choices rather than reporting measurements from a specific organization.'),
('Deployment','The API and workers use separate images and run as non-root processes. The API is stateless and replicated. Worker CPU and memory requests are based on measurements. The database uses persistent storage and a separate backup plan. Network rules allow only required paths. Health checks distinguish a live process from one ready for traffic.'),
('Failure and recovery','If an API exits, the orchestrator starts a replacement. During rollout, readiness checks keep unhealthy instances out of service while old instances serve requests. If a node fails, workloads can move if storage and dependencies remain available. Memory limits protect the node, while alerts flag recurring pressure. The team rehearses rollback and restores backups. Figures 3 and 4 summarize lifecycle and deployment path.'),
('Lessons','The design works because boundaries are explicit: stateless parts can be replaced, durable data is separate, resources are measured, and recovery is tested. Containers help package and schedule software but do not decide database design, credential protection, or regional disaster recovery. Those remain engineering responsibilities. A small platform should use only features it can operate reliably.')]),
('19. Evaluation and Design Recommendations',[
('Measure outcomes','Compare a representative container deployment with a baseline. Measure startup, CPU and memory, tail latency, throughput, image pull time, disk use, restart behavior, and recovery after node loss. Security review should examine privileges, mounts, system-call filters, network policy, and patch response. Repeat under realistic contention; one benchmark rarely represents production.'),
('Good practices','Run as non-root, drop unneeded capabilities, avoid privileged mode, and expose only needed mounts and devices. Set resource requests and limits from observed behavior. Keep images traceable and updated. Store durable data outside the writable layer. Define network access, collect logs centrally, and test graceful shutdown. Use sandboxed or VM-backed isolation when the threat model warrants it.'),
('Adoption decision','Containers fit when repeatable packaging, scaling, or automated placement helps and the organization can operate the platform. They fit poorly when workloads require unusual kernel behavior or the team cannot maintain runtime and cluster. A pilot should include deployment, rollback, monitoring, incident response, and cost measurement. Revisit the decision as needs change.')]),
('20. Conclusion',[
('Balanced view','Container environments run applications efficiently by using one kernel with separated process environments. Namespaces, cgroups, mounts, capabilities, syscall filters, and security policies each handle part of the problem. Runtimes combine them; orchestrators coordinate them across machines. Containers are lightweight, but they are not a complete replacement for VMs or a security guarantee.'),
('Assessment','Containers make applications easier to package, distribute, scale, and replace. Their limits include kernel sharing, persistent state, configuration complexity, and operational dependence. Borg and Kubernetes show how scheduling and reconciliation help at scale, while sandbox research shows that workloads need different isolation strengths. A good strategy starts with workload and trust, then selects controls that fit.'),
('Closing note','Treat a container as a controlled process environment, not as a tiny independent computer. Decide what it may see and use, where its durable data lives, and how it will be monitored and recovered. With these choices made carefully, container technology supports dependable services while preserving the responsibilities of the OS and its operators.')])
]

D=Document(); sec=D.sections[0]
sec.top_margin=Inches(.8); sec.bottom_margin=Inches(.8); sec.left_margin=Inches(1); sec.right_margin=Inches(1)
for name,size in [('Normal',12),('Title',22),('Heading 1',16),('Heading 2',13)]:
 s=D.styles[name]; s.font.name='Times New Roman'; s.font.size=Pt(size); s.font.color.rgb=None
 if name!='Normal': s.font.bold=True; s.paragraph_format.keep_with_next=True
D.styles['Normal'].paragraph_format.line_spacing=1.35; D.styles['Normal'].paragraph_format.space_after=Pt(7); D.styles['Normal'].paragraph_format.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
hp=sec.header.paragraphs[0]; hp.alignment=WD_ALIGN_PARAGRAPH.RIGHT; hp.add_run('CONTAINEROS CASE STUDY').font.size=Pt(9)
fp=sec.footer.paragraphs[0]; fp.alignment=WD_ALIGN_PARAGRAPH.CENTER; fp.add_run('Page ')
fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); fp._p.append(fld)

p=D.add_paragraph(); p.paragraph_format.space_before=Pt(100); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run('CASE STUDY REPORT').bold=True
p=D.add_paragraph(style='Title'); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(24); p.add_run('ContainerOS: A Comprehensive Study of OS-Level Containerization')
p=D.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(20); p.add_run('Operating System | BITE303L')
for line in ['Prepared by: ______________________________','Register number: __________________________','Institution: ________________________________','Submitted to: ______________________________','Academic year: _____________________________']:
 p=D.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(13); p.add_run(line)
D.add_page_break()
D.add_heading('Abstract',1)
for txt in [
'This case study explains how container-based operating environments use operating-system features to run applications with separate views of processes, files, networks, and system resources. “ContainerOS” is used as a practical study topic for the operating-system layer that supports containers; it is not one universally standardized product. The report follows a container from its historical roots through Linux kernel mechanisms and user-space tools, then considers scheduling, security, storage, networking, and deployment.',
'The central idea is simple: a container is a group of ordinary processes whose view and permitted resource use are restricted by cooperating mechanisms. Namespaces shape what those processes see. Cgroups account for and constrain resource use. Capabilities, syscall filtering, filesystem boundaries, and security modules reduce what a process can do. A runtime assembles these controls; an orchestrator places workloads and watches their health. Since containers share a kernel, they usually start quickly and use less memory than full virtual machines, but kernel security and configuration matter.',
'Research on Borg and Kubernetes shows that container technology is also an operations model: declarative workload descriptions, scheduling, monitoring, and recovery support deployment at scale. Work on gVisor shows how isolation can be strengthened for less trusted workloads. The report concludes that containers suit environments where portability and density matter, provided that operators use least privilege, resource limits, image management, monitoring, and a realistic understanding of the security boundary.'] : D.add_paragraph(txt)
D.add_paragraph('Keywords: operating systems, containers, Linux namespaces, cgroups, Docker, Kubernetes, isolation, virtualization')
D.add_page_break()
D.add_heading('Contents',1)
for title,_ in chapters: D.add_paragraph(title)
D.add_paragraph('21. References (MLA Format)')

for title,subs in chapters:
 D.add_page_break(); D.add_heading(title,1)
 for sh,txt in subs:
  D.add_heading(sh,2); D.add_paragraph(txt)
 if title.startswith('3.'):
  p=D.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(figs[0],width=Inches(6.2))
  D.add_paragraph('Figure 1. Main layers of a container operating environment.',style='Caption').alignment=WD_ALIGN_PARAGRAPH.CENTER
 if title.startswith('10.'):
  p=D.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(figs[1],width=Inches(6.2))
  D.add_paragraph('Figure 2. Complementary controls that contribute to isolation.',style='Caption').alignment=WD_ALIGN_PARAGRAPH.CENTER
 if title.startswith('18.'):
  for i,img in enumerate(figs[2:]):
   p=D.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(img,width=Inches(6.2))
   D.add_paragraph(f'Figure {i+3}. '+('A typical container lifecycle.' if i==0 else 'The deployment path from image to hardware.'),style='Caption').alignment=WD_ALIGN_PARAGRAPH.CENTER

D.add_page_break(); D.add_heading('21. References (MLA Format)',1)
refs=[
'Burns, Brendan, et al. “Borg, Omega, and Kubernetes.” ACM Queue, vol. 14, no. 1, 2016, pp. 70–93. Google Research, https://research.google/pubs/borg-omega-and-kubernetes/. Accessed 21 Oct. 2026.',
'Linux Kernel Documentation. “Control Group v2.” The Linux Kernel Documentation, https://docs.kernel.org/admin-guide/cgroup-v2.html. Accessed 21 Oct. 2026.',
'Linux Kernel Documentation. “Namespaces.” The Linux Kernel Documentation, https://man7.org/linux/man-pages/man7/namespaces.7.html. Accessed 21 Oct. 2026.',
'Verma, Abhishek, et al. “Large-Scale Cluster Management at Google with Borg.” Proceedings of the European Conference on Computer Systems (EuroSys), 2015. Google Research, https://research.google/pubs/large-scale-cluster-management-at-google-with-borg/. Accessed 21 Oct. 2026.',
'Young, Adam, et al. “The True Story of gVisor, the Container Sandbox That Makes Security a First-Class Citizen.” USENIX Workshop on Hot Topics in Cloud Computing (HotCloud), 2019, https://www.usenix.org/system/files/hotcloud19-paper-young.pdf. Accessed 21 Oct. 2026.',
'“Containers on a Monolithic OS.” 19th USENIX Symposium on Operating Systems Design and Implementation (OSDI), 2025, https://www.usenix.org/system/files/osdi25-miemietz.pdf. Accessed 21 Oct. 2026.'
]
for ref in refs:
 p=D.add_paragraph(ref); p.paragraph_format.left_indent=Inches(.35); p.paragraph_format.first_line_indent=Inches(-.35); p.paragraph_format.space_after=Pt(10)
D.add_paragraph('Source note: The research papers named in the original case-study document could not be verified during preparation. This bibliography identifies the primary sources used for this expanded report and does not claim to reproduce that original list.')
D.core_properties.title='ContainerOS A Comprehensive Study of OS-Level Containerization'
D.core_properties.subject='Operating systems case study report'
D.core_properties.author=''
D.save(OUT)
print(OUT)
