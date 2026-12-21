import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ApplicationWindow {
 id:w; visible:true; width:600;height:880; title:"FoxOS Pad"; color:"transparent"
 property bool compact: width < 760
 property bool portrait: height >= width
 component Soft:Button {
  id:b
  implicitHeight:44;implicitWidth:Math.max(72,contentItem.implicitWidth+30)
  scale:down?.97:1
  Behavior on scale{NumberAnimation{duration:90;easing.type:Easing.OutCubic}}
  background:Rectangle{radius:14;color:b.down?"#7a66e8":b.highlighted?"#6f5ae0":w.dark?"#343846":"#ece8f7";border.color:b.highlighted?"transparent":w.dark?"#454a5a":"#d8d2e8";border.width:b.highlighted?0:1;Behavior on color{ColorAnimation{duration:120}}}
  contentItem:Text{text:b.text;elide:Text.ElideRight;color:b.down||b.highlighted?"white":w.ink;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter;font.pixelSize:14;font.weight:Font.Medium}
 }
 property var order:initialOrder()
 function initialOrder(){
  let list=restore("home3","order2","0,1,2,3,4,5,6,7,8,9,10,11")
  if(host.pref("native1","0")!=="1")list=list.concat([14,15,16,17])
  if(host.pref("bootPinned","0")!=="1"&&!list.includes(18))list.push(18)
  if(host.pref("vesktop33","0")!=="1"&&!list.includes(19))list.push(19)
  return list
 }
 property var pinned:restore("dock3","pinned2","6,3,2,0,7,5").slice(0,6).concat([12,13])
 property bool captions:host.pref("labels","1")==="1"
 property bool clockOn:host.pref("clockOn","1")==="1"
 property int sizeChoice:Number(host.pref("iconSize","76"))
 function restore(key,old,defaultList){
  let data=JSON.parse(host.pref(key,"null"))||host.pref(old,defaultList).split(",").map(Number)
  data=data.map(x=>typeof x!=="string"?x:/\/(foxui-|dev\.vencord\.)?vesktop(-fixed)?\.desktop$/i.test(x)?"fox-vesktop":/\/(foxui-)?foxboot\.desktop$/i.test(x)?"foxboot":x)
  return data.map(x=>typeof x==="number"?x:entries.findIndex(a=>a[2]===x)).filter((x,i,a)=>x>=0&&x<12||x>=14&&x<entries.length).filter((x,i,a)=>a.indexOf(x)===i)
 }
 function persist(d){
  host.save(d?"dock3":"home3",JSON.stringify((d?pinned:order).map(x=>x<14?x:entries[x][2])))
 }
 property string vesIcon:"data:image/svg+xml,"+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128"><defs><linearGradient id="g" x2="0.9" y2="1"><stop stop-color="#8f85ff"/><stop offset="1" stop-color="#4936b9"/></linearGradient></defs><rect width="128" height="128" rx="31" fill="url(#g)"/><path fill="#fff" d="M25 33h20l19 43 19-43h20L75 94H53z"/><circle cx="94" cy="87" r="10" fill="#8fffdc"/></svg>')
 function art(i){if(i===19)return vesIcon;return i>=builtins.length?entries[i][0]:Qt.resolvedUrl("../icons/"+entries[i][0]+".svg")}
 function edit(i){if(i>=0&&i!==12&&i!==13){menu.app=i;menu.open()}}
 Popup{id:menu;property int app:0;anchors.centerIn:parent;modal:true;padding:18;width:Math.min(340,w.width-28);dim:true
  Overlay.modal:Rectangle{color:"#6610151f"}
  enter:Transition{NumberAnimation{property:"opacity";from:0;to:1;duration:140} NumberAnimation{property:"scale";from:.96;to:1;duration:180;easing.type:Easing.OutCubic}}
  exit:Transition{NumberAnimation{property:"opacity";from:1;to:0;duration:110}}
  background:Rectangle{radius:24;color:w.dark?"#242834":"#f7f5fb";border.color:w.dark?"#3a3f4d":"#ded8ea"}
  contentItem:ColumnLayout{spacing:10
   Label{Layout.fillWidth:true;horizontalAlignment:Text.AlignHCenter;elide:Text.ElideRight;text:w.entries[menu.app][1];color:w.ink;font.pixelSize:20;font.weight:Font.DemiBold;Layout.bottomMargin:6}
   Soft{Layout.fillWidth:true;text:w.order.includes(menu.app)?"Убрать с рабочего стола":"Добавить на рабочий стол"
    onClicked:{let i=menu.app;menu.close();w.order=w.order.includes(i)?w.order.filter(n=>n!==i):w.order.concat([i]);w.persist(false);w.page=0}}
   Soft{Layout.fillWidth:true;text:w.pinned.includes(menu.app)?"Убрать из дока":"Закрепить в доке"
    onClicked:{let i=menu.app;menu.close();let a=w.pinned.slice(0,-2);w.pinned=(a.includes(i)?a.filter(n=>n!==i):a.slice(0,5).concat([i])).concat([12,13]);w.persist(true)}}
   Soft{Layout.fillWidth:true;text:"Открыть";highlighted:true;onClicked:{menu.close();w.press(menu.app)}}
  }
 }
 property bool flip:host.pref("flip","0")==="1"
 property int page:0
 property string wallpaper:host.pref("wallpaper","")
 property var wallpapers:["orbit","wallpapers/aurora","wallpapers/midnight","wallpapers/amethyst","wallpapers/ocean","wallpapers/sunset","wallpapers/graphite","wallpapers/foxos","dusk","dawn"].map(n=>Qt.resolvedUrl("../assets/"+n+".png").toString())
 onWallpaperChanged:if(wallpaper)host.save("wallpaper",wallpaper)
 property int dragging:-1
 property bool fromDock:false
 property string level:host.battery()
 Timer{interval:15000;repeat:true;running:true;onTriggered:w.level=host.battery()}
 Image{id:ghost;z:400;visible:w.dragging>=0;width:92;height:92;opacity:.92;source:visible?w.art(w.dragging):"";scale:1.04}
 function moveIcon(x,y) {
  for(let r of [gridItems,dockItems]){
   for(let i=0;i<r.count;i++){
    let t=r.itemAt(i),pt=t.mapFromItem(w.contentItem,x,y)
    if(!t.contains(pt))continue
    let isDock=r===dockItems
    let a=(isDock?pinned:order).slice()
    if((isDock&&! (i<a.length-2))||(fromDock&&!isDock))return
    let old=a.indexOf(dragging)
    if(old>=0)a[old]=a[i]
    a[i]=dragging
    if(isDock)pinned=a;else order=a
    persist(isDock)
    return
   }
  }
 }
 property string launching:""
 function openApp(path) {if(!launch.running){launching=path;launch.start()}}
 property var builtins:[
 ["photos","Галерея","fox-photos"],["clock","Часы","fox-clock"],["notes","Заметки",3],["files","Файлы","fox-files"],["telegram","Telegram","telegram"],["control","Настройки",2],
 ["web","Браузер","teos"],["term","Терминал","fox-term"],["calc","Калькулятор","fox-calc"],["text","Редактор","fox-text"],["monitor","Система","fox-monitor"],["network","Сеть","fox-network"],
 ["tasks","Окна",1],["library","Приложения",4],["camera","Камера","fox-camera"],["music","Музыка","fox-music"],["store","Магазин","fox-store"],["updates","Обновления","fox-updates"],["foxboot","FoxBoot","foxboot"],["vesktop","Vesktop","fox-vesktop"]]
 property var entries:builtins.concat(catalog.map(a=>["image://app/"+a.icon,a.title,a.path]))
 function press(i){
  let a=entries[i][2]
  if(typeof a==="number"){if(a===1)host.refresh();page=a;return}
  if(a.startsWith("/")){openApp(a);return}
  if(a==="foxboot"||a.startsWith("fox-")){openApp(a);return}
  if(a==="telegram"){host.run("foxlaunch",["telegram"]);return}
  let item=catalog.find(o=>o.path.endsWith("/"+a+".desktop"))
  if(item)openApp(item.path)
  else {notice.text="Приложение не установлено";toast.open()}
 }
 component IconTile:Item{
  id:tile;property int appIndex;property bool compact:false
  property real side:compact?Math.min(58,width-6):Math.min(w.sizeChoice,width*.68,height-34)
  scale:hitbox.pressed?.9:1
  Behavior on scale{NumberAnimation{duration:120;easing.type:Easing.OutCubic}}
  Column{width:parent.width;anchors.centerIn:parent;spacing:compact?0:8
   Item{anchors.horizontalCenter:parent.horizontalCenter;width:tile.side;height:width
    Rectangle{anchors.fill:parent;radius:tile.compact?18:Math.max(20,width*0.28);color:"#18ffffff";visible:hitbox.pressed}
    Image{anchors.centerIn:parent;width:parent.width;height:parent.height;source:w.art(tile.appIndex);sourceSize.width:160;sourceSize.height:160;smooth:true;mipmap:true}
   }
   Label{visible:!tile.compact&&w.captions;width:tile.width-4;horizontalAlignment:Text.AlignHCenter;elide:Text.ElideRight;maximumLineCount:1;anchors.horizontalCenter:parent.horizontalCenter;text:w.entries[tile.appIndex][1];font.pixelSize:13;font.weight:Font.Medium;color:"#f5f4fa";style:Text.Raised;styleColor:"#660f1020"}
  }
  MouseArea{id:hitbox;anchors.fill:parent;preventStealing:held;pressAndHoldInterval:380;property point origin
   property bool held:false
   function track(m){let p=mapToItem(w.contentItem,m.x,m.y);ghost.x=p.x-46;ghost.y=p.y-46}
   onPressed:held=false
   onPressAndHold:m=>{if(tile.appIndex===12||tile.appIndex===13)return;origin=Qt.point(m.x,m.y);held=true;w.dragging=tile.appIndex;w.fromDock=tile.compact;track(m)}
   onPositionChanged:m=>{if(held)track(m)}
   onReleased:m=>{if(held){let p=mapToItem(w.contentItem,m.x,m.y);if(Math.hypot(m.x-origin.x,m.y-origin.y)<15)w.edit(tile.appIndex);else w.moveIcon(p.x,p.y);w.dragging=-1}}
   onCanceled:w.dragging=-1
   onClicked:if(!held)w.press(tile.appIndex)
  }
 }
 property bool typing:active&&((page===4&&query.activeFocus)||(page===3&&notes.activeFocus))
 onTypingChanged:if(Qt.application.arguments.indexOf("--test")<0&&Qt.application.arguments.indexOf("--capture")<0)fieldEvent.restart()
 Timer{id:fieldEvent;interval:20;onTriggered:host.run("foxfield",[w.typing?"on":"off"])}
 onPageChanged:{if(page!==4)query.focus=false;if(page!==3)notes.focus=false;reveal.restart()}
 onActiveChanged: if(active && page!==0) reveal.restart()
 SequentialAnimation {
  id:launch
  NumberAnimation{target:surface;property:"scale";to:0.985;duration:90;easing.type:Easing.OutCubic}
  ScriptAction{script:host.run("foxlaunch",[w.launching])}
  NumberAnimation{target:surface;property:"scale";to:1;duration:220;easing.type:Easing.OutCubic}
 }
 ParallelAnimation{
  id:reveal
  NumberAnimation{target:pages;property:"opacity";from:0;to:1;duration:180}
  NumberAnimation{target:pages;property:"y";from:10;to:0;duration:220;easing.type:Easing.OutCubic}
 }
 Component.onCompleted:{persist(false);persist(true);host.save("vesktop33","1");host.save("bootPinned","1");host.save("native1","1");reveal.start();if(Qt.application.arguments.indexOf("--settings")>=0)page=2}
 property var tasks:[]
 property string theme:host.pref("theme","auto")
 property date now:new Date()
 property bool dark:theme==="auto"?(now.getHours()<7||now.getHours()>=19):theme==="dark"
 property color ink:dark?"#f4f2f8":"#1f1a2d"
 property color subink:dark?"#b8b3c8":"#625a74"
 property color glass:dark?"#dd1f2330":"#f2f6f3fb"
 property color panel:dark?"#1d202a":"#f5f3f9"
 property color card:dark?"#282c38":"#ffffff"
 property string pins:host.pref("pins","teos.desktop|org.gnome.Nautilus.desktop|foot.desktop|org.gnome.Calculator.desktop")
 Timer{interval:30000;running:true;repeat:true;onTriggered:w.now=new Date()}
 Connections{target:host
  function onWindows(items){w.tasks=items}
  function onIssue(message){notice.text=message;toast.open()}
 }
 Popup{id:toast;x:(parent.width-width)/2;y:parent.height-170;width:Math.min(360,parent.width-40);padding:14;modal:false;focus:false;closePolicy:Popup.NoAutoClose
  background:Rectangle{radius:18;color:w.dark?"#e82a2f3d":"#f2ffffff";border.color:w.dark?"#50576a":"#d9d4e6"}
  contentItem:Label{id:notice;wrapMode:Text.Wrap;color:w.ink;font.pixelSize:14;horizontalAlignment:Text.AlignHCenter}
  enter:Transition{NumberAnimation{property:"opacity";from:0;to:1;duration:120}}
  exit:Transition{NumberAnimation{property:"opacity";from:1;to:0;duration:120}}
  onOpened:hide.restart();Timer{id:hide;interval:2800;onTriggered:toast.close()}}
 background:Item{
  Image{id:wall;anchors.fill:parent;sourceSize.width:1920;asynchronous:true;source:w.wallpaper?w.wallpaper:w.wallpapers[0];fillMode:Image.PreserveAspectCrop}
  Rectangle{anchors.fill:parent;color:"#120f18";opacity:w.dark?0.28:0.12}
  Rectangle{anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;height:180;
   gradient:Gradient{GradientStop{position:0;color:"#50000000"} GradientStop{position:1;color:"#00000000"}}}
 }
 component Tile:Rectangle{radius:24;color:w.glass;border.color:w.dark?"#3a4050":"#dfe2ee";border.width:1;Behavior on color{ColorAnimation{duration:180}}}
 component Key:Button{
  property string glyph
  implicitWidth:48;implicitHeight:48
  scale:down?0.92:1
  Behavior on scale{NumberAnimation{duration:90;easing.type:Easing.OutCubic}}
  background:Rectangle{radius:16;color:parent.down?"#846ef0":"#6d59dd"}
  contentItem:Image{source:"qrc:/icons/"+parent.glyph+".svg";sourceSize.width:24;sourceSize.height:24;fillMode:Image.Pad;opacity:parent.enabled?1:.5}
 }

 Item{scale:w.page===2?Math.min(1,w.width/980,w.height/760):1;transformOrigin:Item.TopLeft;width:w.width/scale;height:w.height/scale
 ColumnLayout{
  id:surface;anchors.fill:parent;anchors.margins:w.compact?16:28;spacing:w.compact?12:18
  TextField{id:query;onAccepted:focus=false;visible:w.page===4;Layout.fillWidth:true;implicitHeight:48;placeholderText:"Поиск приложений";leftPadding:18;rightPadding:18;font.pixelSize:15;color:w.ink;placeholderTextColor:w.subink
   background:Rectangle{radius:16;color:w.dark?"#cc242834":"#eef7f5fb";border.color:w.dark?"#43495a":"#d8d4e6"}
  }
  StackLayout{id:pages;Layout.minimumHeight:0;Layout.minimumWidth:0;currentIndex:w.page;Layout.fillWidth:true;Layout.fillHeight:true
   ColumnLayout{spacing:w.compact?10:16
    Item{visible:w.clockOn&&w.height>=560;Layout.fillWidth:true;Layout.minimumHeight:w.compact?96:122;Layout.maximumHeight:w.compact?96:122
     Column{anchors.horizontalCenter:parent.horizontalCenter;anchors.verticalCenter:parent.verticalCenter;spacing:2
      Label{anchors.horizontalCenter:parent.horizontalCenter;text:w.now.toLocaleString(Qt.locale("ru_RU"),"HH:mm");color:"#fbfaff";font.pixelSize:w.compact?54:72;font.weight:Font.Light;font.letterSpacing:-2;renderType:Text.NativeRendering}
      Label{anchors.horizontalCenter:parent.horizontalCenter;text:w.now.toLocaleString(Qt.locale("ru_RU"),"dddd, d MMMM");color:"#e8e6f2";font.pixelSize:w.compact?15:18;font.weight:Font.Normal;opacity:.92}
     }
     MouseArea{anchors.fill:parent;onClicked:w.press(1)}
    }
    Item{Layout.fillHeight:true;Layout.fillWidth:true
     Flickable{id:desktop;anchors.fill:parent;anchors.leftMargin:w.compact?w.width*.03:w.width*.08;anchors.rightMargin:anchors.leftMargin;clip:true;contentHeight:tiles.height;boundsBehavior:Flickable.StopAtBounds
      Grid{id:tiles;width:desktop.width;columns:w.width>=1100?6:w.width>=760?5:w.width>=520?4:4;rowSpacing:w.compact?6:10;columnSpacing:0
       Repeater{id:gridItems;model:w.order.length
        IconTile{appIndex:w.order[index]||0;width:tiles.width/tiles.columns;height:w.compact?102:Math.max(112,Math.min(148,Math.floor((desktop.height-10)/Math.max(2,Math.ceil(w.order.length/tiles.columns)))));opacity:w.dragging===appIndex?0.35:1;Behavior on opacity{NumberAnimation{duration:120}}}
       }
      }
     }
    }
    Item{Layout.fillWidth:true;implicitHeight:18
     Row{anchors.centerIn:parent;spacing:8;visible:w.page===0
      Repeater{model:1
       Rectangle{width:7;height:7;radius:4;color:"#f0eef8";opacity:1}}
     }
    }
   }
   Item{Layout.fillWidth:true;Layout.fillHeight:true
    ColumnLayout{anchors.fill:parent;anchors.margins:w.compact?0:10;spacing:14
     RowLayout{Layout.fillWidth:true
      Label{text:"Открытые окна";font.pixelSize:24;font.weight:Font.DemiBold;color:"#f6f4fa";Layout.fillWidth:true}
      Soft{text:"На главный экран";onClicked:w.page=0}
     }
     Label{visible:!w.tasks.length;Layout.fillWidth:true;Layout.fillHeight:true;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter;text:"Нет открытых приложений";color:"#ddd9e8";font.pixelSize:18;opacity:.8}
     GridView{id:taskGrid;visible:w.tasks.length>0;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;cellWidth:w.compact?width/2:Math.max(260,width/Math.min(3,Math.max(1,w.tasks.length)));cellHeight:Math.min(260,cellWidth*0.72);model:w.tasks
      delegate:Item{width:taskGrid.cellWidth;height:taskGrid.cellHeight
       Rectangle{anchors.fill:parent;anchors.margins:8;radius:22;color:w.dark?"#cc242834":"#eef7f5fb";border.color:w.dark?"#464c5d":"#ddd8ea"}
       ColumnLayout{anchors.fill:parent;anchors.margins:20;spacing:10
        RowLayout{Layout.fillWidth:true;spacing:10
         Rectangle{width:42;height:42;radius:14;color:"#6f5ae0"
          Label{anchors.centerIn:parent;text:(modelData.title||"?").charAt(0).toUpperCase();color:"white";font.pixelSize:18;font.weight:Font.DemiBold}
         }
         ColumnLayout{Layout.fillWidth:true;spacing:2
          Label{Layout.fillWidth:true;text:modelData.title||"Окно";elide:Text.ElideRight;color:w.ink;font.pixelSize:16;font.weight:Font.Medium}
          Label{Layout.fillWidth:true;text:modelData.app_id||"";elide:Text.ElideRight;color:w.subink;font.pixelSize:12}
         }
         Key{glyph:"close";implicitWidth:40;implicitHeight:40;onClicked:{host.run("swaymsg",["[con_id="+modelData.id+"] kill"]);reload.restart()}}
        }
        Item{Layout.fillHeight:true}
        Soft{Layout.fillWidth:true;text:"Открыть";highlighted:true;onClicked:{host.run("swaymsg",["[con_id="+modelData.id+"] focus"]);w.page=0}}
       }
      }
     }
    }
    Timer{id:reload;interval:500;onTriggered:host.refresh()}
   }
   Rectangle{
    id:settings;radius:28;color:w.panel;border.color:w.dark?"#353a48":"#ddd8e8"
    property int section:0
    property var info:({})
    property var names:["Оформление","Экран и звук","Подключения","Приложения","Об устройстве"]
    onVisibleChanged:if(visible)host.inspect()
    onSectionChanged:{host.inspect();fade.restart()}
    Connections{target:host;function onStateReady(data){settings.info=data}}
    Timer{interval:3500;running:settings.visible&&settings.section!==0;repeat:true;onTriggered:host.inspect()}
    component Heading:Label{color:w.ink;font.pixelSize:18;font.weight:Font.DemiBold}
    component Detail:Label{color:w.subink;font.pixelSize:14;wrapMode:Text.Wrap;Layout.fillWidth:true}
    component Panel:Rectangle{color:w.card;radius:20;Layout.fillWidth:true;border.color:w.dark?"#3a3f4d":"#e3deee"}
    RowLayout{anchors.fill:parent;anchors.margins:w.compact?14:24;spacing:w.compact?14:24
     ColumnLayout{visible:!w.compact;Layout.preferredWidth:240;Layout.maximumWidth:260;Layout.fillHeight:true;spacing:8
      Heading{text:"Настройки";font.pixelSize:28;Layout.bottomMargin:10}
      Repeater{model:settings.names
       Rectangle{Layout.fillWidth:true;implicitHeight:54;radius:14;color:index===settings.section?"#6f5ae0":"transparent"
        Behavior on color{ColorAnimation{duration:120}}
        RowLayout{anchors.fill:parent;anchors.margins:12;spacing:12
         Image{source:Qt.resolvedUrl("../icons/"+["photos","control","network","library","monitor"][index]+".svg");sourceSize.width:30;sourceSize.height:30;opacity:index===settings.section?1:.8}
         Label{text:modelData;font.pixelSize:15;font.weight:Font.Medium;color:index===settings.section?"white":w.ink;Layout.fillWidth:true;elide:Text.ElideRight}
        }
        MouseArea{anchors.fill:parent;onClicked:settings.section=index}
       }
      }
      Item{Layout.fillHeight:true}
      Detail{text:"FoxOS Pad   ·   1.1"}
     }
     Rectangle{visible:!w.compact;Layout.fillHeight:true;width:1;color:w.ink;opacity:.1}
     ColumnLayout{id:detail;Layout.fillWidth:true;Layout.fillHeight:true;spacing:14
      NumberAnimation{id:fade;target:detail;property:"opacity";from:.5;to:1;duration:160}
      RowLayout{Layout.fillWidth:true;spacing:10
       Soft{visible:w.compact;text:"Назад";onClicked:w.page=0}
       Heading{text:settings.names[settings.section];font.pixelSize:w.compact?22:28;Layout.fillWidth:true}
       Soft{text:"Обновления";onClicked:w.press(17)}
      }
      Flickable{visible:w.compact;Layout.fillWidth:true;implicitHeight:44;contentWidth:tabs.width;clip:true;interactive:contentWidth>width
       Row{id:tabs;spacing:8
        Repeater{model:settings.names
         Soft{text:modelData;highlighted:index===settings.section;onClicked:settings.section=index}
        }
       }
      }
      StackLayout{Layout.fillWidth:true;Layout.fillHeight:true;currentIndex:settings.section
       ColumnLayout{spacing:14
        Panel{implicitHeight:108
         ColumnLayout{anchors.fill:parent;anchors.margins:18;spacing:12
          Heading{text:"Тема"}
          RowLayout{spacing:10;Repeater{model:["Светлая","Тёмная","Авто"]
           Soft{Layout.fillWidth:true;text:modelData;highlighted:w.theme===["light","dark","auto"][index];onClicked:{w.theme=["light","dark","auto"][index];host.save("theme",w.theme)}}
          }}
         }
        }
        Panel{implicitHeight:210
         ColumnLayout{anchors.fill:parent;anchors.margins:18;spacing:10
          Heading{text:"Обои"}
          RowLayout{Layout.fillWidth:true;spacing:8
           Repeater{model:w.wallpapers
            Rectangle{Layout.fillWidth:true;Layout.preferredWidth:1;implicitHeight:102;radius:12;color:(w.wallpaper||w.wallpapers[0])===modelData?"#7a62e8":"transparent";border.color:(w.wallpaper||w.wallpapers[0])===modelData?"#9a86f0":"transparent"
             Image{anchors.fill:parent;anchors.margins:4;source:modelData;sourceSize.width:260;fillMode:Image.PreserveAspectCrop;asynchronous:true;smooth:true}
             MouseArea{anchors.fill:parent;onClicked:w.wallpaper=modelData}
            }
           }
          }
          Detail{text:"Выберите фон рабочего стола."}
         }
        }
        RowLayout{Layout.fillWidth:true;spacing:10
         Soft{Layout.fillWidth:true;text:"Подписи";highlighted:w.captions;onClicked:{w.captions=!w.captions;host.save("labels",w.captions?"1":"0")}}
         Soft{Layout.fillWidth:true;text:"Часы";highlighted:w.clockOn;onClicked:{w.clockOn=!w.clockOn;host.save("clockOn",w.clockOn?"1":"0")}}
         Soft{Layout.fillWidth:true;text:"Значки "+w.sizeChoice;onClicked:{w.sizeChoice=w.sizeChoice===76?92:w.sizeChoice===92?60:76;host.save("iconSize",String(w.sizeChoice))}}
         Soft{Layout.fillWidth:true;text:"Режим ПК";onClicked:host.run("foxdesk",["toggle"])}
        }
        Item{Layout.fillHeight:true}
       }
       ColumnLayout{spacing:14
        Repeater{model:["Яркость","Громкость"]
         Panel{implicitHeight:104
          ColumnLayout{anchors.fill:parent;anchors.margins:18;spacing:8
           Heading{text:modelData+"    "+(slide.enabled?Math.round(slide.value)+"%":"—")}
           Slider{id:slide;Layout.fillWidth:true;implicitHeight:44;from:index===0?5:0;to:100;stepSize:1
            property var actual:index===0?settings.info.brightness:settings.info.volume
            enabled:actual!==undefined&&actual>=0
            Binding{target:slide;property:"value";value:slide.actual||0;when:!slide.pressed;restoreMode:Binding.RestoreNone}
            onMoved:apply.restart()
            Timer{id:apply;interval:60;onTriggered:{let n=Math.round(slide.value);host.run(index===0?"foxstate":"wpctl",index===0?[String(n)]:["set-volume","@DEFAULT_AUDIO_SINK@",n+"%"]);sync.restart()}}
            background:Rectangle{x:slide.leftPadding;y:(slide.height-height)/2;width:slide.availableWidth;height:8;radius:4;color:w.dark?"#4a4f62":"#d9d3ea";Rectangle{width:slide.visualPosition*parent.width;height:parent.height;radius:4;color:"#7a62e8"}}
            handle:Rectangle{width:24;height:24;radius:12;x:slide.leftPadding+slide.visualPosition*(slide.availableWidth-width);y:(slide.height-height)/2;color:"white";border.color:"#8a79d8";border.width:1}
           }
          }
         }
        }
        Soft{text:settings.info.muted?"Включить звук":"Без звука";highlighted:!!settings.info.muted;onClicked:{host.run("wpctl",["set-mute","@DEFAULT_AUDIO_SINK@","toggle"]);sync.restart()}}
        Heading{text:"Ориентация"}
        RowLayout{spacing:8
         Repeater{model:["Портрет","Альбом","180°","270°","Авто"]
          Soft{property string mode:["normal","90","180","270","auto"][index]
           Layout.minimumWidth:54;Layout.preferredWidth:1;Layout.fillWidth:true;text:modelData;enabled:index!==4||!!settings.info.sensor;opacity:enabled?1:0.38
           highlighted:settings.info.orientation===mode
           onClicked:{host.run("foxrotate",[mode]);sync.restart()}
          }
         }
        }
        RowLayout{spacing:10;Soft{text:"Выход звука";onClicked:host.run("foxapp",["devices","audio"])} Soft{text:"Автоблокировка";onClicked:host.run("foxapp",["devices"])}}
        Detail{visible:!settings.info.sensor;text:"Автоповорот недоступен: акселерометр не обнаружен."}
        Timer{id:sync;interval:250;onTriggered:host.inspect()}
        Item{Layout.fillHeight:true}
       }
       ColumnLayout{spacing:14
        Heading{text:"Wi-Fi"}
        Detail{text:settings.info.wifi||"—"}
        Soft{text:"Bluetooth, звук и батарея";onClicked:host.run("foxapp",["devices","bluetooth"])}
        Soft{text:"Настроить подключения";onClicked:host.run("foxlaunch",["fox-network"])}
        Soft{text:"Сохранённые сети Wi-Fi";onClicked:host.run("foxapp",["devices","wifi"])}
        Item{Layout.fillHeight:true}
       }
       ColumnLayout{spacing:12
        Soft{text:"FoxBoot";onClicked:w.press(18)}
        Soft{text:"Открытые окна";onClicked:w.press(12)}
        Soft{text:"Таймер экрана и блокировка";onClicked:host.run("foxapp",["devices"])}
        Soft{text:"Фоновые процессы";onClicked:w.press(10)}
        Soft{text:"Все приложения";onClicked:w.press(13)}
        Item{Layout.fillHeight:true}
       }
       ColumnLayout{spacing:14
        Heading{text:"FoxOS Pad  ·  1.1"}
        Detail{text:"FoxUI 3.6   ·   ARM64"}
        Detail{text:"Ядро Linux   "+(settings.info.kernel||"—")}
        Detail{text:"Свободно   "+(settings.info.space||"—")}
        Detail{text:"Батарея   "+w.level+(settings.info.status==="Charging"?"   ·   Зарядка":"")}
        Detail{text:"Lenovo Tab M11    ·    Mali-G52    ·    1200 × 1920"}
        Soft{text:"Статистика батареи";onClicked:host.run("foxapp",["devices","battery"])}
        Detail{text:"https://0xdead.lol/"}
        Item{Layout.fillHeight:true}
       }
      }
     }
    }
   }
   Tile{
    ColumnLayout{anchors.fill:parent;anchors.margins:20;spacing:12
     RowLayout{Layout.fillWidth:true
      Label{text:"Заметки";font.pixelSize:24;font.weight:Font.DemiBold;color:w.ink;Layout.fillWidth:true}
      Label{text:notes.text.length+" симв.";color:w.subink;font.pixelSize:13}
      Soft{text:"Готово";onClicked:notes.focus=false}
     }
     ScrollView{Layout.fillHeight:true;Layout.fillWidth:true
      TextArea{id:notes;font.pixelSize:18;wrapMode:TextEdit.Wrap;color:w.ink;placeholderTextColor:w.subink;placeholderText:"Напишите заметку…";text:host.pref("note","");onTextChanged:host.save("note",text);background:null;padding:6}
     }
    }
   }
   GridView{id:grid;clip:true;cellWidth:width/Math.max(3,Math.floor(width/150));cellHeight:138
    model:[{title:"Vesktop",path:"fox-vesktop",icon:""},{title:"FoxBoot",path:"foxboot",icon:""}].concat(catalog.filter(a=>!(/\/(foxui-|dev\.vencord\.)?(vesktop(-fixed)?|foxboot)\.desktop$/i.test(a.path)))).filter(a=>!["org.gnome.Loupe","org.gnome.clocks","org.gnome.Nautilus","org.gnome.TextEditor","org.gnome.Calculator","org.gnome.SystemMonitor","nm-connection-editor","foot"].some(k=>a.path.endsWith("/"+k+".desktop"))&&a.title.toLowerCase().includes(query.text.toLowerCase()))
    delegate:Item{
     width:grid.cellWidth;height:128
     scale:hit.pressed?0.9:1
     Behavior on scale{NumberAnimation{duration:110;easing.type:Easing.OutCubic}}
     Column{anchors.centerIn:parent;spacing:8
      Rectangle{anchors.horizontalCenter:parent.horizontalCenter;width:72;height:72;radius:20;color:w.dark?"#2a2f3a":"#f3f1f8";border.color:w.dark?"#3e4454":"#ddd8e8"
       Image{anchors.centerIn:parent;width:50;height:50;source:modelData.path==="fox-vesktop"?w.art(19):modelData.path==="foxboot"?w.art(18):"image://app/"+modelData.icon;smooth:true;mipmap:true}
      }
      Label{width:grid.cellWidth-10;horizontalAlignment:Text.AlignHCenter;elide:Text.ElideRight;maximumLineCount:1;text:modelData.title;color:"#f6f4fa";font.pixelSize:13;style:Text.Raised;styleColor:"#550f1020"}
     }
     MouseArea{id:hit;anchors.fill:parent;onClicked:w.openApp(modelData.path)
      onPressAndHold:{let i=w.entries.findIndex(a=>modelData.path.endsWith("/"+a[2]+".desktop")||modelData.path===a[2]);w.edit(i)}
     }
    }
   }
  }
  Item{visible:!w.typing&&w.page!==2;Layout.alignment:Qt.AlignHCenter;Layout.bottomMargin:w.compact?6:10;implicitWidth:Math.min(w.width-28,dockRow.width+28);implicitHeight:84
   Rectangle{anchors.fill:parent;radius:30;color:w.dark?"#b81d212c":"#c8f3f1f8";border.color:w.dark?"#4a5062":"#d8d4e5"}
   Flickable{anchors.fill:parent;anchors.margins:10;clip:true;contentWidth:dockRow.width;contentHeight:height;interactive:contentWidth>width
    Row{id:dockRow;spacing:w.compact?6:10;anchors.verticalCenter:parent.verticalCenter
     Repeater{id:dockItems;model:w.pinned.length
      IconTile{appIndex:w.pinned[index];compact:true;implicitWidth:w.compact?52:62;implicitHeight:64}
     }
    }
   }
  }
 }
 }
 Rectangle{
  id:bootCover;anchors.fill:parent;z:600;color:"#141722";visible:opacity>0
  enabled:visible
  Column{anchors.centerIn:parent;spacing:14
   Image{anchors.horizontalCenter:parent.horizontalCenter;source:Qt.resolvedUrl("../icons/fox.svg");width:88;height:88;smooth:true}
   Label{anchors.horizontalCenter:parent.horizontalCenter;text:"FoxOS Pad";font.pixelSize:30;font.weight:Font.DemiBold;color:"#f3f5ff"}
   Label{anchors.horizontalCenter:parent.horizontalCenter;text:"";font.pixelSize:13;color:"#b8bdd0"}
  }
  SequentialAnimation on opacity{PauseAnimation{duration:260} NumberAnimation{to:0;duration:260;easing.type:Easing.OutCubic}}
 }
 Shortcut{sequence:"Escape";onActivated:w.page=0}
 Connections{target:host;function onHome(){w.page=0;query.focus=false;notes.focus=false}}
}
