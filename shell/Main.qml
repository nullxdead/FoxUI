import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ApplicationWindow {
 id:w; visible:true; width:600;height:880; title:"FoxOS Pad"
 component Soft:Button {
  id:b
  implicitHeight:48;implicitWidth:Math.max(70,contentItem.implicitWidth+32)
  scale:down?.92:1
  Behavior on scale{NumberAnimation{duration:110}}
  background:Rectangle{radius:15;color:b.down||b.highlighted?"#7168de":w.dark?"#343844":"#e4dcfa";Behavior on color{ColorAnimation{duration:120}}}
  contentItem:Text{text:b.text;elide:Text.ElideRight;color:b.down||b.highlighted?"white":w.ink;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter;font.pixelSize:16;font.weight:Font.Medium}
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
 Popup{id:menu;property int app:0;anchors.centerIn:parent;modal:true;padding:16;width:Math.min(316,w.width-20)
  background:Tile{}
  contentItem:ColumnLayout{spacing:9
   Label{Layout.fillWidth:true;horizontalAlignment:Text.AlignHCenter;elide:Text.ElideRight;text:w.entries[menu.app][1];color:w.ink;font.pixelSize:19;font.bold:true;Layout.bottomMargin:8}
   Soft{Layout.fillWidth:true;text:w.order.includes(menu.app)?"Убрать со стола":"На рабочий стол"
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
 Image{id:ghost;z:400;visible:w.dragging>=0;width:90;height:90;opacity:.95;source:visible?w.art(w.dragging):""}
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
  property real side:compact?Math.min(60,width-3):Math.min(w.sizeChoice,width*.72,height-32)
  scale:hitbox.pressed?.86:1
  Behavior on scale{NumberAnimation{duration:155;easing.type:Easing.OutCubic}}
  Column{width:parent.width;anchors.centerIn:parent;spacing:7
   Image{anchors.horizontalCenter:parent.horizontalCenter;width:tile.side;height:width;source:w.art(tile.appIndex);sourceSize.width:144;sourceSize.height:144}
   Label{visible:!tile.compact&&w.captions;width:tile.width-5;horizontalAlignment:Text.AlignHCenter;elide:Text.ElideRight;anchors.horizontalCenter:parent.horizontalCenter;text:w.entries[tile.appIndex][1];font.pixelSize:15;font.weight:Font.Medium;color:"white";style:Text.Raised;styleColor:"#80312255"}
  }
  MouseArea{id:hitbox;anchors.fill:parent;preventStealing:held;pressAndHoldInterval:400;property point origin
   property bool held:false
   function track(m){let p=mapToItem(w.contentItem,m.x,m.y);ghost.x=p.x-45;ghost.y=p.y-45}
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
  NumberAnimation{target:surface;property:"scale";to:0.965;duration:115;easing.type:Easing.InCubic}
  ScriptAction{script:host.run("foxlaunch",[w.launching])}
  NumberAnimation{target:surface;property:"scale";to:1;duration:350;easing.type:Easing.OutCubic}
 }
 ParallelAnimation{
  id:reveal
  NumberAnimation{target:pages;property:"opacity";from:0;to:1;duration:235}
  NumberAnimation{target:pages;property:"scale";from:0.93;to:1;duration:360;easing.type:Easing.OutCubic}
 }
 Component.onCompleted:{persist(false);persist(true);host.save("vesktop33","1");host.save("bootPinned","1");host.save("native1","1");reveal.start();if(Qt.application.arguments.indexOf("--settings")>=0)page=2}
 property var tasks:[]
 property string theme:host.pref("theme","auto")
 property date now:new Date()
 property bool dark:theme==="auto"?(now.getHours()<7||now.getHours()>=19):theme==="dark"
 property color ink:dark?"#faf7ff":"#25163f"
 property color glass:dark?"#ef232630":"#eff6f7ff"
 property string pins:host.pref("pins","teos.desktop|org.gnome.Nautilus.desktop|foot.desktop|org.gnome.Calculator.desktop")
 Timer{interval:30000;running:true;repeat:true;onTriggered:w.now=new Date()}
 Connections{target:host
  function onWindows(items){w.tasks=items}
  function onIssue(message){notice.text=message;toast.open()}
 }
 Popup{id:toast;anchors.centerIn:parent;Label{id:notice; width:260;wrapMode:Text.Wrap} onOpened:hide.restart();Timer{id:hide;interval:3500;onTriggered:toast.close()}}
 background:Image{sourceSize.width:1920;asynchronous:true;source:w.wallpaper?w.wallpaper:w.wallpapers[0];fillMode:Image.PreserveAspectCrop}
 component Tile:Rectangle{radius:23;color:w.glass;Behavior on color{ColorAnimation{duration:230}}}
 component Key:Button{
  property string glyph
  implicitWidth:54;implicitHeight:54
  scale:down?0.86:1
  Behavior on scale{NumberAnimation{duration:140;easing.type:Easing.OutBack}}
  background:Rectangle{radius:18;color:parent.down?"#a14cff":"#7549db"}
  contentItem:Image{source:"qrc:/icons/"+parent.glyph+".svg";sourceSize.width:28;sourceSize.height:28;fillMode:Image.Pad}
 }
 Item{scale:w.page===2?Math.min(1,w.width/865,w.height/685):1;transformOrigin:Item.TopLeft;width:w.width/scale;height:w.height/scale
 ColumnLayout{
  id:surface;anchors.fill:parent;anchors.margins:20;spacing:14
  TextField{id:query;onAccepted:focus=false;visible:w.page===4;Layout.fillWidth:true;implicitHeight:48;placeholderText:"Поиск";leftPadding:18;background:Tile{} color:w.ink}
  StackLayout{id:pages;Layout.minimumHeight:0;Layout.minimumWidth:0;currentIndex:w.page;Layout.fillWidth:true;Layout.fillHeight:true
   ColumnLayout{spacing:12
    Item{visible:w.clockOn&&w.height>=620;Layout.fillWidth:true;Layout.minimumHeight:88;Layout.maximumHeight:88;clip:true
     Row{anchors.centerIn:parent;spacing:22
      Label{text:w.now.toLocaleString(Qt.locale("ru_RU"),"hh:mm");color:"white";font.pixelSize:52;font.weight:Font.DemiBold;font.letterSpacing:-1}
      Label{anchors.verticalCenter:parent.verticalCenter;text:w.now.toLocaleString(Qt.locale("ru_RU"),"dddd, d MMMM");color:"#f4f4ff";font.pixelSize:19}
     }
     MouseArea{anchors.fill:parent;onClicked:w.press(1)}
    }
    Flickable{id:desktop;clip:true;Layout.fillHeight:true;Layout.fillWidth:true;Layout.leftMargin:w.width*.05;Layout.rightMargin:w.width*.05;contentHeight:tiles.height;boundsBehavior:Flickable.StopAtBounds
     Grid{id:tiles;width:desktop.width;columns:width>=960?6:width>=600?4:Math.max(2,Math.floor(width/110))
      Repeater{id:gridItems;model:w.order.length
       IconTile{appIndex:w.order[index]||0;width:tiles.width/tiles.columns;height:Math.max(104,Math.min(166,Math.floor(desktop.height/Math.max(2,Math.ceil(w.order.length/tiles.columns)))));NumberAnimation on opacity{from:0;to:1;duration:250+Math.min(index,12)*26}}
      }
     }
    }
   }
   ListView{clip:true;spacing:8;model:w.tasks
    remove:Transition{NumberAnimation{property:"opacity";to:0;duration:170}}
    add:Transition{NumberAnimation{property:"opacity";from:0;to:1;duration:170}}
    delegate:Tile{width:ListView.view.width;height:64
     RowLayout{anchors.fill:parent;anchors.margins:5
      Soft{Layout.fillWidth:true;Layout.fillHeight:true;text:modelData.title;onClicked:{host.run("swaymsg",["[con_id="+modelData.id+"] focus"]);w.page=0}}
      Key{glyph:"close";onClicked:{host.run("swaymsg",["[con_id="+modelData.id+"] kill"]);reload.restart()}}
     }
    }
    Timer{id:reload;interval:500;onTriggered:host.refresh()}
    Label{visible:!w.tasks.length;text:"Нет других окон";color:"white"}
   }
   Rectangle{
    id:settings;radius:30;color:w.dark?"#191c25":"#f4f2fb"
    property int section:0
    property var info:({})
    property var names:["Оформление","Экран и звук","Подключения","Приложения","Об устройстве"]
    property color card:w.dark?"#262a35":"white"
    onVisibleChanged:if(visible)host.inspect()
    onSectionChanged:{host.inspect();fade.restart()}
    Connections{target:host;function onStateReady(data){settings.info=data}}
    Timer{interval:3500;running:settings.visible&&settings.section!==0;repeat:true;onTriggered:host.inspect()}
    component Heading:Label{color:w.ink;font.pixelSize:18;font.weight:Font.DemiBold}
    component Detail:Label{color:w.ink;opacity:.76;font.pixelSize:16;wrapMode:Text.Wrap;Layout.fillWidth:true}
    component Panel:Rectangle{color:settings.card;radius:22;Layout.fillWidth:true}
    RowLayout{anchors.fill:parent;anchors.margins:22;spacing:26
     ColumnLayout{Layout.preferredWidth:Math.min(settings.width*.28,285);Layout.maximumWidth:Math.min(settings.width*.3,285);Layout.fillHeight:true;spacing:8
      Heading{text:"Настройки";font.pixelSize:27;Layout.bottomMargin:14}
      Repeater{model:settings.names
       Rectangle{Layout.fillWidth:true;implicitHeight:60;radius:17;color:index===settings.section?"#7444dc":settings.card
        Behavior on color{ColorAnimation{duration:160}}
        RowLayout{anchors.fill:parent;anchors.margins:12;spacing:12
         Image{source:Qt.resolvedUrl("../icons/"+["photos","control","network","library","monitor"][index]+".svg");sourceSize.width:34;sourceSize.height:34}
         Label{text:modelData;font.pixelSize:16;font.weight:Font.Medium;color:index===settings.section?"white":w.ink;Layout.fillWidth:true;elide:Text.ElideRight}
        }
        MouseArea{anchors.fill:parent;onClicked:settings.section=index}
       }
      }
      Item{Layout.fillHeight:true}
      Detail{text:"FoxOS Pad   ·   1.0 DP"}
     }
     Rectangle{Layout.fillHeight:true;width:1;color:w.ink;opacity:.12}
     ColumnLayout{id:detail;Layout.fillWidth:true;Layout.fillHeight:true;spacing:16
      NumberAnimation{id:fade;target:detail;property:"opacity";from:.35;to:1;duration:190}
      RowLayout{Layout.fillWidth:true
       Heading{text:settings.names[settings.section];font.pixelSize:26;Layout.fillWidth:true}
       Soft{text:"Обновления";onClicked:w.press(17)}
      }
      StackLayout{Layout.fillWidth:true;Layout.fillHeight:true;currentIndex:settings.section
       ColumnLayout{spacing:16
        Panel{implicitHeight:118
         ColumnLayout{anchors.fill:parent;anchors.margins:17
          Heading{text:"Тема"}
          RowLayout{Repeater{model:["Светлая","Тёмная","Авто"]
           Soft{Layout.fillWidth:true;text:modelData;highlighted:w.theme===["light","dark","auto"][index];onClicked:{w.theme=["light","dark","auto"][index];host.save("theme",w.theme)}}
          }}
         }
        }
        Panel{implicitHeight:215
         ColumnLayout{anchors.fill:parent;anchors.margins:17
          Heading{text:"Обои"}
          RowLayout{Layout.fillWidth:true;spacing:7
           Repeater{model:w.wallpapers
            Rectangle{Layout.fillWidth:true;Layout.preferredWidth:1;implicitHeight:105;radius:10;color:(w.wallpaper||w.wallpapers[0])===modelData?"#9764ff":"transparent"
             Image{anchors.fill:parent;anchors.margins:5;source:modelData;sourceSize.width:300;fillMode:Image.PreserveAspectCrop;asynchronous:true}
             MouseArea{anchors.fill:parent;onClicked:w.wallpaper=modelData}
            }
           }
          }
          Detail{text:"Нажмите на изображение, чтобы сменить фон."}
         }
        }
        RowLayout{Layout.fillWidth:true
         Soft{Layout.fillWidth:true;text:"Подписи";highlighted:w.captions;onClicked:{w.captions=!w.captions;host.save("labels",w.captions?"1":"0")}}
         Soft{Layout.fillWidth:true;text:"Часы";highlighted:w.clockOn;onClicked:{w.clockOn=!w.clockOn;host.save("clockOn",w.clockOn?"1":"0")}}
         Soft{Layout.fillWidth:true;text:"Значки "+w.sizeChoice;onClicked:{w.sizeChoice=w.sizeChoice===76?92:w.sizeChoice===92?60:76;host.save("iconSize",String(w.sizeChoice))}}
         Soft{Layout.fillWidth:true;text:"Режим ПК";onClicked:host.run("foxdesk",["toggle"])}
        }
        Item{Layout.fillHeight:true}
       }
       ColumnLayout{spacing:16
        Repeater{model:["Яркость","Громкость"]
         Panel{implicitHeight:112
          ColumnLayout{anchors.fill:parent;anchors.margins:20
           Heading{text:modelData+"    "+(slide.enabled?Math.round(slide.value)+"%":"—")}
           Slider{id:slide;Layout.fillWidth:true;implicitHeight:50;from:index===0?5:0;to:100;stepSize:1
            property var actual:index===0?settings.info.brightness:settings.info.volume
            enabled:actual!==undefined&&actual>=0
            Binding{target:slide;property:"value";value:slide.actual||0;when:!slide.pressed;restoreMode:Binding.RestoreNone}
            onMoved:apply.restart()
            Timer{id:apply;interval:60;onTriggered:{let n=Math.round(slide.value);host.run(index===0?"foxstate":"wpctl",index===0?[String(n)]:["set-volume","@DEFAULT_AUDIO_SINK@",n+"%"]);sync.restart()}}
            background:Rectangle{x:slide.leftPadding;y:(slide.height-height)/2;width:slide.availableWidth;height:15;radius:8;color:"#7864a644";Rectangle{width:slide.visualPosition*parent.width;height:parent.height;radius:8;color:"#9562ff"}}
            handle:Rectangle{width:32;height:32;radius:16;x:slide.leftPadding+slide.visualPosition*(slide.availableWidth-width);y:(slide.height-height)/2;color:"white";border.color:"#b598ed";border.width:2}
           }
          }
         }
        }
        Soft{text:settings.info.muted?"Включить звук":"Без звука";highlighted:!!settings.info.muted;onClicked:{host.run("wpctl",["set-mute","@DEFAULT_AUDIO_SINK@","toggle"]);sync.restart()}}
        Heading{text:"Ориентация"}
        RowLayout{
         Repeater{model:["Портрет","Альбом","180°","270°","Авто"]
          Soft{property string mode:["normal","90","180","270","auto"][index]
           Layout.minimumWidth:54;Layout.preferredWidth:1;Layout.fillWidth:true;text:modelData;enabled:index!==4||!!settings.info.sensor;opacity:enabled?1:0.38
           highlighted:settings.info.orientation===mode
           onClicked:{host.run("foxrotate",[mode]);sync.restart()}
          }
         }
        }
        RowLayout{Soft{text:"Выход звука";onClicked:host.run("foxapp",["devices","audio"])} Soft{text:"Автоблокировка";onClicked:host.run("foxapp",["devices"])}}
        Detail{visible:!settings.info.sensor;text:"Автоповорот недоступен. Система не видит акселерометр."}
        Timer{id:sync;interval:250;onTriggered:host.inspect()}
        Item{Layout.fillHeight:true}
       }
       ColumnLayout{spacing:20
        Heading{text:"Wi-Fi"}
        Detail{text:settings.info.wifi||"—"}
        Soft{text:"Bluetooth, звук и батарея";onClicked:host.run("foxapp",["devices","bluetooth"])}
        Soft{text:"Настроить подключения";onClicked:host.run("foxlaunch",["fox-network"])}
        Soft{text:"Сохранённые сети Wi-Fi";onClicked:host.run("foxapp",["devices","wifi"])}
        Item{Layout.fillHeight:true}
       }
       ColumnLayout{spacing:16
        Soft{text:"FoxBoot";onClicked:w.press(18)}
        Soft{text:"Открытые окна";onClicked:w.press(12)}
        Soft{text:"Таймер экрана и блокировка";onClicked:host.run("foxapp",["devices"])}
        Soft{text:"Фоновые процессы";onClicked:w.press(10)}
        Soft{text:"Все приложения";onClicked:w.press(13)}
        Item{Layout.fillHeight:true}
       }
       ColumnLayout{spacing:18
        Heading{text:"FoxOS Pad  ·  1.1"}
        Detail{text:"FoxUI 3.3   ·   ARM64"}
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
    ColumnLayout{anchors.fill:parent;anchors.margins:18
     RowLayout{Layout.fillWidth:true
      Label{text:"Заметки";font.pixelSize:23;font.bold:true;color:w.ink;Layout.fillWidth:true}
      Label{text:notes.text.length+" симв.";color:w.ink}
      Soft{text:"Готово";onClicked:notes.focus=false}
     }
     ScrollView{Layout.fillHeight:true;Layout.fillWidth:true
     TextArea{id:notes;font.pixelSize:20;wrapMode:TextEdit.Wrap;color:w.ink;placeholderText:"Заметка";text:host.pref("note","");onTextChanged:host.save("note",text)}
     }
    }
   }
   GridView{id:grid;clip:true;cellWidth:width/Math.max(1,Math.floor(width/138));cellHeight:132
    model:[{title:"Vesktop",path:"fox-vesktop",icon:""},{title:"FoxBoot",path:"foxboot",icon:""}].concat(catalog.filter(a=>!(/\/(foxui-|dev\.vencord\.)?(vesktop(-fixed)?|foxboot)\.desktop$/i.test(a.path)))).filter(a=>!["org.gnome.Loupe","org.gnome.clocks","org.gnome.Nautilus","org.gnome.TextEditor","org.gnome.Calculator","org.gnome.SystemMonitor","nm-connection-editor","foot"].some(k=>a.path.endsWith("/"+k+".desktop"))&&a.title.toLowerCase().includes(query.text.toLowerCase()))
    delegate:Item{
     width:grid.cellWidth;height:128
     scale:hit.pressed?0.87:1
     Behavior on scale{NumberAnimation{duration:165;easing.type:Easing.OutBack}}
     NumberAnimation on opacity {from:0;to:1;duration:220+Math.min(index,12)*32}
     Rectangle{anchors.horizontalCenter:parent.horizontalCenter;y:6;width:74;height:74;radius:22;color:"#f7f4ff"
      Image{anchors.centerIn:parent;width:56;height:56;source:modelData.path==="fox-vesktop"?w.art(19):modelData.path==="foxboot"?w.art(18):"image://app/"+modelData.icon}
     }
     Label{y:86;width:parent.width;horizontalAlignment:Text.AlignHCenter;elide:Text.ElideRight;text:modelData.title;color:"white";style:Text.Outline;styleColor:"#77312255"}
     MouseArea{id:hit;anchors.fill:parent;onClicked:w.openApp(modelData.path)
      onPressAndHold:{let i=w.entries.findIndex(a=>modelData.path.endsWith("/"+a[2]+".desktop")||modelData.path===a[2]);w.edit(i)}
     }
    }
   }
  }
  Rectangle{visible:!w.typing&&w.page!==2;radius:28;color:"#55c0c9ec";border.color:"#60ffffff";Layout.alignment:Qt.AlignHCenter
   Layout.bottomMargin:12
   NumberAnimation on scale {from:0.7;to:1;duration:520;easing.type:Easing.OutBack}
   implicitWidth:Math.min(w.width-36,dock.width+20);implicitHeight:80
   Flickable{anchors.fill:parent;anchors.margins:10;clip:true;contentWidth:dock.width
    Row{id:dock;spacing:8
     Repeater{id:dockItems;model:w.pinned.length
      IconTile{appIndex:w.pinned[index];compact:true;implicitWidth:Math.min(64,Math.max(42,(w.width-118)/8));implicitHeight:60}
     }
    }
   }
  }
 }
 }
 Rectangle{
  id:bootCover;anchors.fill:parent;z:600;color:"#161922";visible:opacity>0
  enabled:visible
  Column{anchors.centerIn:parent;spacing:16
   Image{anchors.horizontalCenter:parent.horizontalCenter;source:Qt.resolvedUrl("../icons/fox.svg");width:92;height:92}
   Label{text:"FoxOS Pad";font.pixelSize:28;font.weight:Font.DemiBold;color:"#f3f5ff"}
   NumberAnimation on scale{from:.78;to:1;duration:440;easing.type:Easing.OutCubic}
  }
  SequentialAnimation on opacity{PauseAnimation{duration:330} NumberAnimation{to:0;duration:300;easing.type:Easing.OutCubic}}
 }
 Shortcut{sequence:"Escape";onActivated:w.page=0}
 Connections{target:host;function onHome(){w.page=0;query.focus=false;notes.focus=false}}
}
