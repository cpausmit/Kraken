#!/usr/bin/env python3
#---------------------------------------------------------------------------------------------------
# make_diagrams.py -- draw the two Kraken documentation pictures for the dashboard
#
#   images/kraken-states.svg        life of one work unit (one input file -> one output file)
#   images/kraken-architecture.svg  agents, schedds, storage, databases and the numbered steps
#
# Both share one palette (a state is colored by where it lives, a panel by what it is) and the same
# step numbers 1-8, so a transition in the state diagram can be found in the architecture picture.
# The fonts are those of the dashboard (style.css: "Kraken Play"); a standalone viewer falls back
# to Arial. Rerun after changing Kraken's flow:   ./make_diagrams.py   (writes into ./images)
#---------------------------------------------------------------------------------------------------
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "'Kraken Play', Play, 'Liberation Sans', Arial, sans-serif"
MONO = "'Kraken Mono', 'Noto Sans Mono', 'DejaVu Sans Mono', monospace"

NAVY = '#0B1B2B'
INK  = '#2A3A4A'
GREY = '#5A6A7A'
#        stroke     fill       what
DB   = ('#2E7D5B', '#E7F4EC')  # Bambu database and catalog
COND = ('#2B6CB0', '#E6EFFA')  # HTCondor: schedds, workers
STOR = ('#7A4FB0', '#F1EAFA')  # Tier-2 storage
FAIL = ('#C0392B', '#FBEAE8')  # failures
CALC = ('#5A6A7A', '#F0F2F4')  # computed state (no place of its own)
FIBS = ('#1F7A8C', '#E4F3F5')  # FiBS checkFile engines
AGNT = ('#0B1B2B', '#EEF1F5')  # Kraken agents
CONF = ('#7A6A4A', '#F7F3EA')  # configuration

NUMS = '①②③④⑤⑥⑦⑧'

def esc(s):
    return s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

class Svg:
    def __init__(self,w,h,title,desc):
        self.w, self.h = w, h
        self.out = []
        self.head = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"'
            f' font-family="{FONT}" role="img" aria-labelledby="t d">',
            f'<title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc>',
            '<defs>',
            f'<marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7"'
            f' orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>',
            f'<marker id="ahr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7"'
            f' orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{FAIL[0]}"/></marker>',
            '</defs>',
            f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="10" fill="#FFFFFF" stroke="#E3CFCF"/>']
    def add(self,s):
        self.out.append(s)
    def text(self,x,y,s,size=12,color=INK,weight='normal',anchor='start',mono=False,style=''):
        fam = f' font-family="{MONO}"' if mono else ''
        st = f' font-style="{style}"' if style else ''
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}"'
                 f' text-anchor="{anchor}"{fam}{st}>{esc(s)}</text>')
    def badge(self,x,y,n,color=NAVY):
        # numbered step marker, centred at x,y
        if n in NUMS:
            n = str(NUMS.index(n)+1)
        self.add(f'<circle cx="{x}" cy="{y}" r="9" fill="{color}"/>')
        self.add(f'<text x="{x}" y="{y+4}" font-size="11.5" font-weight="bold" fill="#FFFFFF"'
                 f' text-anchor="middle">{n}</text>')
    def label(self,x,y,n,lines,anchor='start',color=INK,size=11.5):
        # a step label: badge then text; anchor refers to the whole block
        widths = [ len(l)*size*0.53 for l in lines ]
        bw = 22 if n else 0
        w = bw + max(widths)
        x0 = x if anchor=='start' else (x - w if anchor=='end' else x - w/2)
        if n:
            self.badge(x0+9,y-4,n,FAIL[0] if color==FAIL[0] else NAVY)
        for i,l in enumerate(lines):
            self.text(x0+bw,y+i*(size+3),l,size=size,color=color,weight='bold' if i==0 else 'normal')
    def arrow(self,pts,color=INK,dash=False,both=False,width=1.6):
        d = 'M' + ' L'.join(f'{x},{y}' for x,y in pts)
        m = 'ahr' if color==FAIL[0] else 'ah'
        extra = ' stroke-dasharray="6 4"' if dash else ''
        start = f' marker-start="url(#{m})"' if both else ''
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"'
                 f' stroke-linejoin="round"{extra}{start} marker-end="url(#{m})"/>')
    def box(self,x,y,w,h,pal,title,lines=(),bar=False,mono_lines=False,tsize=15,lsize=11.5):
        (stroke,fill) = pal
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}"'
                 f' stroke="{stroke}" stroke-width="1.6"/>')
        if bar:   # counted as present by reviewd
            self.add(f'<path d="M{x+1},{y+9} a8,8 0 0 1 8,-8 h2 v{h-2} h-2 a8,8 0 0 1 -8,-8 z"'
                     f' fill="{NAVY}"/>')
            self.add(f'<rect x="{x+1}" y="{y+1}" width="7" height="{h-2}" rx="0" fill="{NAVY}"/>')
        tx = x + (18 if bar else 12)
        self.text(tx,y+22,title,size=tsize,color=stroke,weight='bold')
        for i,l in enumerate(lines):
            self.text(tx,y+40+i*(lsize+3.5),l,size=lsize,color=GREY,mono=mono_lines)
    def panel(self,x,y,w,h,pal,title,sub=''):
        (stroke,fill) = pal
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}"'
                 f' stroke="{stroke}" stroke-width="1.4"/>')
        self.text(x+14,y+24,title,size=14.5,color=stroke,weight='bold')
        if sub:
            self.text(x+w-12,y+24,sub,size=11,color=GREY,anchor='end')
    def chip(self,x,y,w,h,pal,name,meta,role):
        (stroke,fill) = pal
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="#FFFFFF"'
                 f' stroke="{stroke}" stroke-width="1.2"/>')
        self.text(x+10,y+19,name,size=13,color=stroke,weight='bold')
        if meta:
            self.text(x+w-9,y+19,meta,size=10.5,color=GREY,anchor='end')
        for i,l in enumerate(role if isinstance(role,(list,tuple)) else [role]):
            self.text(x+10,y+36+i*14,l,size=11,color=INK)
    def write(self,name):
        path = os.path.join(HERE,'images',name)
        with open(path,'w') as f:
            f.write('\n'.join(self.head + self.out + ['</svg>']) + '\n')
        return path
    def inline(self):
        # for embedding in a page: no fixed size, scales with its container
        head = self.head[0].replace(f' width="{self.w}" height="{self.h}"',' width="100%"')
        return '\n'.join([head] + self.head[1:] + self.out + ['</svg>'])

#---------------------------------------------------------------------------------------------------
def states():
    s = Svg(1180,660,'Kraken: life of one work unit',
            'State diagram of one Kraken work unit (one input file producing one output file): '
            'missing, queued, running, held, uploaded as _copy, uploaded as _tmp, rejected, done '
            'and cataloged, with the agent or program that moves it between states.')
    s.text(40,44,'Life of one work unit',size=22,color=NAVY,weight='bold')
    s.text(40,66,'one input file (LFN) of a request → one output file.  States are colored by where '
           'they live; the numbers are the steps of the architecture picture.',size=12.5,color=GREY)

    W,H = 200,74
    c1,c2,c3,c4 = 40,340,640,940
    r0,r1,r2,r3 = 100,240,390,540
    cy = lambda r: r + H/2

    s.box(c1,r1,W,H,DB,'Request',['Requests row + input LFNs','(Lfns) in the Bambu DB'])
    s.box(c2,r1,W,H,CALC,'Missing',['no job in the queue and','no output on storage'])
    s.box(c3,r1,W,H,COND,'Queued',['idle in HTCondor','(schedd submit04/06)'],bar=True)
    s.box(c4,r1,W,H,COND,'Running',['releaseKraken.sh on a worker','download, cmsDriver, cmsRun'],
          bar=True)
    s.box(c3,r0,W,H,FAIL,'Held',['job failed: exit code ≠ 0','or no output; logs on schedd'])
    s.box(c4,r2,W,H,STOR,'Uploaded _copy',['…/<dataset>/tmp_0_<tag>/','<GPACK>_copy.root'],bar=True)
    s.box(c4,r3,W,H,STOR,'Uploaded _tmp',['<GPACK>_tmp.root, waiting','in the checkFile queue'],
          bar=True)
    s.box(c3,r2,W,H,FAIL,'Rejected',['event count ≠ input:','file deleted'])
    s.box(c3,r3,W,H,DB,'Done',['…/<dataset>/<GPACK>.root','+ Files row in Bambu'],bar=True)
    s.box(c2,r3,W,H,DB,'Cataloged',['catalog/t2mit/<cfg>/<ver>/','<dataset>/Files'])

    # 1 request -> missing
    s.arrow([(c1+W,cy(r1)),(c2,cy(r1))])
    s.label(c1+W+50,cy(r1)-12,'①',['add'],anchor='middle')
    # 2 missing -> queued
    s.arrow([(c2+W,cy(r1)),(c3,cy(r1))])
    s.label(c2+W+50,cy(r1)-12,'②',['reviewd'],anchor='middle')
    s.text(c2+W+50,cy(r1)+20,'submit',size=11,color=GREY,anchor='middle')
    # 3 queued <-> running
    s.arrow([(c3+W,cy(r1)-11),(c4,cy(r1)-11)])
    s.label(c3+W+50,cy(r1)-23,'③',['start'],anchor='middle')
    s.arrow([(c4,cy(r1)+13),(c3+W,cy(r1)+13)],dash=True)
    s.text(c3+W+50,cy(r1)+32,'evicted',size=11,color=GREY,anchor='middle')
    # running -> held
    s.arrow([(c4+40,r1),(c4+40,cy(r0)),(c3+W,cy(r0))],color=FAIL[0])
    s.label(c4+50,r1-36,'③',['job fails'],color=FAIL[0])
    # 7 held -> missing
    s.arrow([(c3,cy(r0)),(c2+W/2,cy(r0)),(c2+W/2,r1)],color=FAIL[0])
    s.label(c2+W/2+10,cy(r0)-28,'⑦',['cleanupd: save logs,','count failure, condor_rm'],
            color=FAIL[0])
    # 4 running -> _copy
    s.arrow([(c4+W/2,r1+H),(c4+W/2,r2)])
    s.label(c4+W/2-8,r1+H+30,'④',['job uploads','xrdcp → _copy'],anchor='end')
    # 5 _copy -> _tmp
    s.arrow([(c4+W/2,r2+H),(c4+W/2,r3)])
    s.label(c4+W/2-8,r2+H+30,'⑤',['rename','job or checkFile'],anchor='end')
    # 5 _tmp -> done
    s.arrow([(c4,cy(r3)),(c3+W,cy(r3))])
    s.label(c3+W+50,cy(r3)-12,'⑤',['checkFile'],anchor='middle')
    s.text(c3+W+50,cy(r3)+20,'events = input',size=11,color=GREY,anchor='middle')
    # 5 _tmp -> rejected
    s.arrow([(c4,r3+14),(c3+W+50,r3+14),(c3+W+50,cy(r2)),(c3+W,cy(r2))],color=FAIL[0])
    s.label(c3+W+42,r2+H+30,'⑤',['events ≠ input'],anchor='end',color=FAIL[0])
    # rejected -> missing
    s.arrow([(c3,cy(r2)),(c2+W/2,cy(r2)),(c2+W/2,r1+H)],color=FAIL[0],dash=True)
    s.text(c2+W/2+10,cy(r2)-8,'next reviewd pass',size=11,color=FAIL[0])
    # 6 done -> cataloged
    s.arrow([(c3,cy(r3)),(c2+W,cy(r3))])
    s.label(c2+W+50,cy(r3)-12,'⑥',['catalogd'],anchor='middle')

    # legend
    lx,ly = c1,r2
    s.add(f'<rect x="{lx}" y="{ly}" width="{W+40}" height="{r3+H-ly}" rx="9" fill="#FFFFFF"'
          f' stroke="#D8DEE4"/>')
    s.text(lx+12,ly+22,'Legend',size=13,color=NAVY,weight='bold')
    items = [(DB,'Bambu database, catalog'),(COND,'HTCondor'),(STOR,'Tier-2 storage'),
             (FAIL,'failure'),(CALC,'computed by reviewd')]
    for i,(pal,t) in enumerate(items):
        y = ly+40+i*21
        s.add(f'<rect x="{lx+12}" y="{y-11}" width="22" height="14" rx="3" fill="{pal[1]}"'
              f' stroke="{pal[0]}" stroke-width="1.4"/>')
        s.text(lx+42,y,t,size=11.5)
    y = ly+40+5*21
    s.add(f'<rect x="{lx+12}" y="{y-11}" width="22" height="14" rx="3" fill="#FFFFFF" stroke="{GREY}"/>')
    s.add(f'<rect x="{lx+12}" y="{y-11}" width="6" height="14" fill="{NAVY}"/>')
    s.text(lx+42,y,'reviewd counts the unit',size=11.5)
    s.text(lx+42,y+14,'as present: not resubmitted',size=11.5)
    s.text(lx+12,y+38,'dashed: no action, a consequence',size=11,color=GREY,style='italic')
    return s

#---------------------------------------------------------------------------------------------------
def architecture():
    s = Svg(1180,680,'Kraken architecture',
            'Kraken architecture: configuration, the agents on t3desk000, the HTCondor schedds and '
            'workers, the Bambu database, the FiBS checkFile engines, Tier-2 storage and the catalog '
            'and web pages, connected by the numbered steps 1 to 8 of the state diagram.')
    s.text(40,44,'How Kraken works',size=22,color=NAVY,weight='bold')
    s.text(40,66,'agents on t3desk000 drive the work, HTCondor runs it, FiBS checks it.  Numbered '
           'steps as in the state diagram.',size=12.5,color=GREY)

    # top row
    s.panel(30,90,270,250,CONF,'Configuration')
    conf = [('addRequest.py','request: cfg, version, py, dataset'),
            ('agents/cycle.cfg','active cfg:version:py sets'),
            ('<cfg>/<ver>/<py>.py','(empty for nano: cmsDriver)'),
            ('bin/commonKraken.sh','customise, era, conditions'),
            ('cmssw/<ver>/CMSSW_x','release + kraken_x.tgz'),
            ('cms/jobs/{lfns,jobs}','input file lists')]
    for i,(a,b) in enumerate(conf):
        s.text(44,138+i*33,a,size=12,color=CONF[0],weight='bold',mono=True)
        s.text(44,153+i*33,b,size=11,color=INK)

    s.panel(340,90,460,250,AGNT,'Kraken agents','t3desk000, systemd')
    chips = [((575,125),'reviewd','1 h',['find missing units, submit']),
             ((575,195),'cleanupd','5 min',['held jobs: logs, condor_rm']),
             ((575,265),'trackJobs','timer',['condor → JobAttempts']),
             ((355,125),'monitord','5 min',['cataloging plots']),
             ((355,195),'catalogd','5 min',['checkFile queue, catalogs']),
             ((355,265),'dashboardd','30 s',['status.json, web sync'])]
    for (x,y),n,m,r in chips:
        s.chip(x,y,210,52,AGNT,n,m,r)

    s.panel(880,90,270,250,COND,'HTCondor')
    s.chip(895,125,240,62,COND,'schedds','',['submit04 (paus)','submit06 (cmsprod)'])
    s.chip(895,235,240,90,COND,'worker node','',['releaseKraken.sh:','input via xrootd (AAA),',
                                                    'cmsDriver + cmsRun, upload'])

    # bottom row
    s.panel(30,410,270,180,DB,'Bambu MySQL')
    for i,t in enumerate(['Datasets, Lfns  (inputs)','Requests  (cfg, ver, py)','Files  (outputs done)',
                          'JobAttempts, JobRates']):
        s.text(44,458+i*24,t,size=12,color=INK)

    s.panel(340,410,230,180,DB,'Results')
    s.text(354,458,'catalog/t2mit/',size=12,color=DB[0],weight='bold',mono=True)
    s.text(354,474,'<cfg>/<ver>/<dataset>/',size=11,color=INK,mono=True)
    s.text(354,506,'web dashboard',size=12,color=DB[0],weight='bold')
    s.text(354,522,'public_html/Kraken/agents',size=11,color=INK,mono=True)

    s.panel(610,410,190,180,FIBS,'FiBS checkFile')
    for i,t in enumerate(['20 engines','per file, after 30 min:','_copy → _tmp,',
                          'count events vs. Lfns,','Files row, move to final']):
        s.text(624,458+i*20,t,size=11.5,color=INK)

    s.panel(880,410,270,180,STOR,'Tier-2 storage')
    s.text(894,458,'/store/user/paus/',size=11.5,color=STOR[0],weight='bold',mono=True)
    s.text(894,474,' <cfg>/<ver>/<dataset>/',size=11,color=INK,mono=True)
    s.text(894,496,'  tmp_0_<tag>/',size=11,color=INK,mono=True)
    s.text(894,512,'    <GPACK>_copy.root',size=11,color=INK,mono=True)
    s.text(894,528,'    <GPACK>_tmp.root',size=11,color=INK,mono=True)
    s.text(894,550,'  <GPACK>.root   final',size=11,color=INK,mono=True)

    # arrows
    s.arrow([(300,215),(340,215)])
    s.text(320,207,'cycle',size=10.5,color=GREY,anchor='middle')
    s.arrow([(165,340),(165,410)])                                   # 1 request
    s.label(175,380,'①',['addRequest.py'])
    s.arrow([(785,151),(895,151)])                                   # 2 submit
    s.label(840,141,'②',['submit'],anchor='middle')
    s.text(840,168,'ssh, tarball',size=10.5,color=GREY,anchor='middle')
    s.arrow([(1015,187),(1015,235)])                                 # 3 run
    s.label(1025,215,'③',['run'])
    s.arrow([(785,221),(850,221),(850,172),(895,172)],color=FAIL[0])  # 7 held jobs
    s.label(792,244,'⑦',['held'],color=FAIL[0])
    s.arrow([(895,183),(870,183),(870,291),(785,291)],dash=True)     # trackJobs reads condor
    s.text(792,283,'queue, history',size=10.5,color=GREY)
    s.arrow([(1015,325),(1015,410)])                                 # 4 upload
    s.label(1025,372,'④',['xrdcp _copy'])
    s.arrow([(880,500),(800,500)],both=True)                         # 5 checkFile <-> storage
    s.label(840,490,'⑤',[''],anchor='middle')
    s.arrow([(610,560),(585,560),(585,612),(165,612),(165,590)])      # 5 Files row
    s.text(380,606,'⑤ Files row',size=11,color=GREY,anchor='middle')
    s.arrow([(705,340),(705,410)])                                   # 6 queue tmp files
    s.label(713,380,'⑥',['tmp files'])
    s.arrow([(300,500),(340,500)])                                   # 6 catalogs from Files
    s.label(320,490,'⑥',[''],anchor='middle')
    s.arrow([(455,340),(455,410)])                                   # 8 web
    s.label(463,380,'⑧',['status, web'])

    # step list
    steps = ['① add a request','② reviewd submits missing units','③ HTCondor runs releaseKraken.sh',
             '④ the job uploads its output','⑤ checkFile verifies and catalogs it',
             '⑥ catalogd queues files, writes catalogs','⑦ cleanupd handles held jobs',
             '⑧ dashboardd publishes the status']
    for i,t in enumerate(steps):
        x = 40 + (i%4)*285
        y = 640 + (i//4)*20
        s.text(x,y,t,size=11.5,color=INK)
    return s

#---------------------------------------------------------------------------------------------------
def fill(page,marker,svg):
    # replace what is between <!--MARKER--> and <!--/MARKER--> in the page
    (a,b) = ('<!--%s-->'%marker,'<!--/%s-->'%marker)
    (i,j) = (page.index(a)+len(a),page.index(b))
    return page[:i] + '\n' + svg + '\n' + page[j:]

if __name__ == '__main__':
    (st,ar) = (states(),architecture())
    print(st.write('kraken-states.svg'))
    print(ar.write('kraken-architecture.svg'))
    # the page shows them inline, so that they use the dashboard fonts; ids made unique per figure
    page = os.path.join(HERE,'how.html')
    html = open(page).read()
    html = fill(html,'ARCHITECTURE',ar.inline().replace('id="t"','id="ta"').replace('id="d"','id="da"')
                .replace('"t d"','"ta da"').replace('id="ah"','id="aha"').replace('#ah)','#aha)')
                .replace('id="ahr"','id="ahra"').replace('#ahr)','#ahra)'))
    html = fill(html,'STATES',st.inline())
    open(page,'w').write(html)
    print(page)
