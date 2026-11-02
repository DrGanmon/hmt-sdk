using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
// Text-free assistant status symbol for EFL overlays: an HA-like house with a state-specific animation.
// Listening: blue waves; thinking: violet orbiting dots; answering: green level bars; error: red "!" blinking.
// Self-contained (own Evas imports) so overlay probes and EchoProbe can share it. Evas colours are premultiplied.
sealed class AssistantIcon {
 const string Evas="libevas.so.1";
 [DllImport(Evas)] static extern IntPtr evas_object_polygon_add(IntPtr evas);
 [DllImport(Evas)] static extern void evas_object_polygon_point_add(IntPtr obj,int x,int y);
 [DllImport(Evas)] static extern void evas_object_polygon_points_clear(IntPtr obj);
 [DllImport(Evas)] static extern IntPtr evas_object_rectangle_add(IntPtr evas);
 [DllImport(Evas)] static extern void evas_object_color_set(IntPtr obj,int r,int g,int b,int a);
 [DllImport(Evas)] static extern void evas_object_move(IntPtr obj,int x,int y);
 [DllImport(Evas)] static extern void evas_object_resize(IntPtr obj,int w,int h);
 [DllImport(Evas)] static extern void evas_object_show(IntPtr obj);
 [DllImport(Evas)] static extern void evas_object_hide(IntPtr obj);
 [DllImport(Evas)] static extern void evas_object_pass_events_set(IntPtr obj,int pass);
 public enum State{Hidden,Listening,Thinking,Answering,Error}
 static readonly Dictionary<State,(int r,int g,int b)> Colors=new Dictionary<State,(int,int,int)>{
  {State.Listening,(24,188,242)},{State.Thinking,(126,87,194)},{State.Answering,(67,160,71)},{State.Error,(229,57,53)}};
 readonly IntPtr canvas;readonly int cx,cy,size;
 readonly IntPtr house;readonly IntPtr[] waves=new IntPtr[3],dots=new IntPtr[10],bars=new IntPtr[5];
 readonly List<IntPtr> circuit=new List<IntPtr>(),alert=new List<IntPtr>();
 State state=State.Hidden;double since;
 public State Current=>state;
 public AssistantIcon(IntPtr canvas,int cx,int cy,int size){
  this.canvas=canvas;this.cx=cx;this.cy=cy;this.size=size;
  for(int i=0;i<waves.Length;i++)waves[i]=Poly();
  house=Poly();House(house,1.0);
  int u=Math.Max(2,size/8);
  // White "circuit": stem with a node and two branches.
  foreach(var (x,y,w,h) in new[]{(-u/2,-u,u,size+u),(-u*3/2,-u*2,u*3,u*3),(-size/2,u/2,u,size/2),(size/3,u*3/2,u,size/3),(-size/2,size/2-u/2,size/2,u),(0,size/2+u/2,size/2,u)})circuit.Add(Rect(cx+x,cy+y,w,h));
  // Error mark "!" in place of the circuit.
  alert.Add(Rect(cx-u/2-1,cy-size/2,u+2,size*2/3));alert.Add(Rect(cx-u/2-1,cy+size/3,u+2,u+2));
  for(int i=0;i<dots.Length;i++)dots[i]=Rect(0,0,u+2,u+2);
  for(int i=0;i<bars.Length;i++)bars[i]=Rect(0,0,u+1,u);
  Set(State.Hidden,0);
 }
 IntPtr Poly(){var o=evas_object_polygon_add(canvas);if(o==IntPtr.Zero)throw new Exception("icon polygon");evas_object_pass_events_set(o,1);return o;}
 IntPtr Rect(int x,int y,int w,int h){var o=evas_object_rectangle_add(canvas);if(o==IntPtr.Zero)throw new Exception("icon rectangle");Color(o,255,255,255,255);evas_object_move(o,x,y);evas_object_resize(o,w,h);evas_object_pass_events_set(o,1);return o;}
 static void Color(IntPtr o,int r,int g,int b,int a){a=Math.Max(0,Math.Min(255,a));evas_object_color_set(o,r*a/255,g*a/255,b*a/255,a);}
 void House(IntPtr poly,double scale){
  evas_object_polygon_points_clear(poly);int s=(int)(size*scale);
  foreach(var (x,y) in new[]{(0,-s),(s,-s/8),(s,s),(-s,s),(-s,-s/8)})evas_object_polygon_point_add(poly,cx+x,cy+y);
 }
 static void Visible(IEnumerable<IntPtr> items,bool on){foreach(var o in items)if(on)evas_object_show(o);else evas_object_hide(o);}
 public void Set(State next,double now){
  state=next;since=now;bool shown=next!=State.Hidden;
  Visible(new[]{house},shown);Visible(circuit,shown&&next!=State.Error);Visible(alert,next==State.Error);
  Visible(waves,next==State.Listening);Visible(dots,next==State.Thinking);Visible(bars,next==State.Answering);
  if(shown){var c=Colors[next];Color(house,c.r,c.g,c.b,255);}
  Tick(now);
 }
 // Call about 30 times per second from an Ecore timer on the main loop.
 public void Tick(double now){
  if(state==State.Hidden)return;double t=now-since;var c=Colors[state];
  if(state==State.Listening)
   for(int i=0;i<waves.Length;i++){double p=(t*0.8+i/3.0)%1.0;House(waves[i],1.15+p*1.3);Color(waves[i],c.r,c.g,c.b,(int)(150*(1-p)));}
  else if(state==State.Thinking)
   for(int i=0;i<dots.Length;i++){
    double a=2*Math.PI*i/dots.Length-Math.PI/2;int r=size*2;evas_object_move(dots[i],cx+(int)(r*Math.Cos(a))-size/12,cy+(int)(r*Math.Sin(a))-size/12);
    double lead=(t*1.5)%1.0*dots.Length;double d=(lead-i+dots.Length)%dots.Length;Color(dots[i],c.r,c.g,c.b,(int)(255*Math.Max(0.15,1-d/5)));
   }
  else if(state==State.Answering)
   for(int i=0;i<bars.Length;i++){
    double level=0.35+0.65*Math.Abs(Math.Sin(t*6+i*1.3)*Math.Sin(t*2.3+i));int w=size/4,h=Math.Max(4,(int)(size*1.6*level));
    evas_object_resize(bars[i],w,h);evas_object_move(bars[i],cx-size*3-size/2+i*(w+size/6),cy+size-h);Color(bars[i],c.r,c.g,c.b,230);
   }
  else if(state==State.Error){int a=(int)(255*(0.55+0.45*Math.Cos(t*Math.PI*1.5)));Color(house,c.r,c.g,c.b,a);}
 }
}
