#include <QLocalServer>
#include <QLocalSocket>
#include <QtQuick>
#include <QIcon>
#include <QOpenGLContext>
#include <QOpenGLFunctions>
class Icons:public QQuickImageProvider {
public:
 Icons():QQuickImageProvider(Pixmap){}
 QPixmap requestPixmap(const QString &id,QSize *s,const QSize &) override {
  QIcon i=id.startsWith("/")?QIcon(id):QIcon::fromTheme(id);
  auto p=(i.isNull()?QIcon(":/icons/fox.svg"):i).pixmap(112);
  *s=p.size(); return p;
 }
};
class Host:public QObject {
 Q_OBJECT
public:
 QVariantList apps;
 Host(){
  QSet<QString> seen;
  for(auto dir:QStandardPaths::standardLocations(QStandardPaths::ApplicationsLocation)){
   QDir d(dir);
   for(auto f:d.entryList({"*.desktop"},QDir::Files)){
    if(seen.contains(f)) continue;
    seen.insert(f);
    QSettings a(d.filePath(f),QSettings::IniFormat);
    a.beginGroup("Desktop Entry");
    if(a.value("Hidden").toBool()||a.value("NoDisplay").toBool()||a.value("Type")!="Application"||!a.contains("Exec")) continue;
    apps<<QVariantMap{{"title",a.value("Name["+QLocale().name().section('_',0,0)+"]",a.value("Name"))},{"icon",a.value("Icon","application-x-executable")},{"path",d.filePath(f)}};
   }
  }
 }
 Q_INVOKABLE QString battery(){
  QFile f("/sys/class/power_supply/battery/capacity");
  return f.open(QIODevice::ReadOnly)?QString::fromUtf8(f.readAll().trimmed())+"%":"";
 }
 Q_INVOKABLE QString pref(QString k,QString def){return QSettings().value(k,def).toString();}
 Q_INVOKABLE void save(QString k,QString v){QSettings().setValue(k,v);}
 Q_INVOKABLE void run(QString cmd,QStringList args){
  auto p=new QProcess(this);
  connect(p,&QProcess::errorOccurred,this,[=]{emit issue(p->errorString());p->deleteLater();});
  connect(p,&QProcess::finished,this,[=](int r){if(r)emit issue(cmd+" "+QString::fromUtf8(p->readAllStandardError()).left(120));p->deleteLater();});
  p->start(cmd,args);
 }
 Q_INVOKABLE void launch(QString path){run("gio",{"launch",path});}
 Q_INVOKABLE void refresh(){
  auto p=new QProcess(this);
  connect(p,&QProcess::finished,this,[=](int){
   QVariantList tasks;
   std::function<void(QJsonObject)> walk=[&](QJsonObject o){
    if((o["app_id"].isString()||o["window"].isDouble())&&o["app_id"]!="foxshell")
     tasks<<QVariantMap{{"title",o["name"].toString()},{"id",o["id"].toInt()}};
    for(auto key:{"nodes","floating_nodes"})for(auto n:o[key].toArray()) walk(n.toObject());
   };
   walk(QJsonDocument::fromJson(p->readAllStandardOutput()).object()); emit windows(tasks);p->deleteLater();
  });
  p->start("swaymsg",{"-rt","get_tree"});
 }
 Q_INVOKABLE void inspect(){
  auto proc=new QProcess(this);
  connect(proc,&QProcess::finished,this,[this,proc](int code){
   if(!code)emit stateReady(QJsonDocument::fromJson(proc->readAllStandardOutput()).object().toVariantMap());
   proc->deleteLater();
  });
  connect(proc,&QProcess::errorOccurred,this,[proc]{proc->deleteLater();});
  proc->start(QCoreApplication::applicationDirPath()+"/../scripts/foxstate",QStringList{});
 }
signals:
 void stateReady(QVariantMap data);
 void home();
 void windows(QVariantList items);
 void issue(QString message);
};
int main(int argc,char **argv){
 QGuiApplication app(argc,argv);
 app.setOrganizationName("FoxOS");app.setApplicationName("foxshell");app.setDesktopFileName("foxshell");
 QIcon::setThemeName("Adwaita");
 Host h; QQmlApplicationEngine e;
 QLocalServer server; server.listen("foxhome-"+QString::number(QCoreApplication::applicationPid())); QObject::connect(&server,&QLocalServer::newConnection,&h,[&]{server.nextPendingConnection()->deleteLater();emit h.home();});
 e.addImageProvider("app",new Icons);
 e.rootContext()->setContextProperty("host",&h);
 e.rootContext()->setContextProperty("catalog",h.apps);
 auto ui=QCoreApplication::applicationDirPath()+"/../shell/Main.qml"; e.load(QFile::exists(ui)?QUrl::fromLocalFile(ui):QUrl("qrc:/shell/Main.qml"));
 if(e.rootObjects().isEmpty())return 1;
 auto w=qobject_cast<QQuickWindow*>(e.rootObjects().first());
 QObject::connect(w,&QQuickWindow::sceneGraphInitialized,w,[]{
  auto c=QOpenGLContext::currentContext();
  QByteArray r=c?(const char*)c->functions()->glGetString(GL_RENDERER):"unknown";
  qInfo()<<"GL renderer"<<r;
  if(qEnvironmentVariableIsSet("FOX_REQUIRE_GPU")&&!r.toLower().contains("panfrost"))QMetaObject::invokeMethod(qApp,"quit",Qt::QueuedConnection);
 },Qt::DirectConnection);
 if(app.arguments().contains("--capture")){w->resize(1280,800);QTimer::singleShot(950,w,[w]{w->grabWindow().scaledToWidth(800,Qt::SmoothTransformation).save("home.png");qApp->quit();});}
 if(app.arguments().contains("--test"))QTimer::singleShot(1400,&app,&QCoreApplication::quit);
 return app.exec();
}
#include "main.moc"
