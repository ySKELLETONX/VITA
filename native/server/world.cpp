#include "world.hpp"
#include "storage.hpp"
#include <algorithm>
#include <cmath>
#include <random>
#include <set>
#include <cstdio>

namespace vita {
Json Player::state(uint32_t peer_version,bool far) const {
  Json j={{"id",id},{"name",name},{"ack_seq",ack_seq},{"spawn_epoch",spawn_epoch},
    {"respawn_seq",respawn_seq},{"simulation",{{"position",{{"x",x},{"y",y}}}}}};
  // v5 only: engine pose or null until the player's bridge reports one.
  if(peer_version>=5) j["engine"]=pose&&!far ? Json{{"pose_seq",pose_seq},{"pose",pose_json(*pose)}} : Json(nullptr);
  if(peer_version>=8&&pose&&!far&&!pose->weapon.empty()) j["engine"]["weapon"]=pose->weapon;
  if(peer_version>=8&&pose&&!far&&pose->fire) j["engine"]["fire"]={{"x",(*pose->fire)[0]},{"y",(*pose->fire)[1]},{"z",(*pose->fire)[2]}};
  // v7 only, and only while the player reports being in a vehicle.
  if(peer_version>=7&&pose&&!far&&pose->vehicle) {
    const auto& v=*pose->vehicle;
    j["engine"]["vehicle"]={{"model",v.model},{"seat",v.seat},{"driver",v.driver?Json(*v.driver):Json(nullptr)},
      {"position",{{"x",v.x},{"y",v.y},{"z",v.z}}},{"forward",{{"x",v.fx},{"y",v.fy},{"z",v.fz}}},
      {"up",{{"x",v.ux},{"y",v.uy},{"z",v.uz}}}};
    if(!v.spec.empty()) j["engine"]["vehicle"]["spec"]=v.spec;
  }
  return j;
}
bool valid_pose(const EnginePose& p) {
  return std::isfinite(p.x)&&std::isfinite(p.y)&&std::isfinite(p.z)&&std::isfinite(p.heading)&&
    std::abs(p.x)<=max_engine_xy&&std::abs(p.y)<=max_engine_xy&&std::abs(p.z)<=max_engine_z&&
    std::abs(p.heading)<=360&&(!p.vehicle||valid_vehicle(p))&&
    (!p.fire||std::hypot((*p.fire)[0]-p.x,(*p.fire)[1]-p.y,(*p.fire)[2]-p.z)<=max_fire_distance);
}
bool valid_vehicle(const EnginePose& p) {
  const auto& v=*p.vehicle;
  auto chars=[](const std::string& s,const char* allowed){return s.find_first_not_of(allowed)==std::string::npos;};
  auto unit=[](double a,double b,double c){auto n=std::hypot(a,b,c);return std::isfinite(n)&&std::abs(n-1)<0.1;};
  return v.model.size()==16&&chars(v.model,"0123456789abcdef")&&v.seat>=0&&v.seat<=15&&
    (!v.driver||(v.driver->size()==36&&chars(*v.driver,"0123456789abcdef-")))&&
    std::hypot(v.x-p.x,v.y-p.y,v.z-p.z)<=max_vehicle_offset&&unit(v.fx,v.fy,v.fz)&&unit(v.ux,v.uy,v.uz)&&
    std::abs(v.fx*v.ux+v.fy*v.uy+v.fz*v.uz)<0.1;
}
Json pose_json(const EnginePose& p) {
  return {{"position",{{"x",p.x},{"y",p.y},{"z",p.z}}},{"heading",p.heading}};
}
std::string uuid_v4() {
  std::random_device rd;
  unsigned char b[16];
  for (auto& v : b) v = static_cast<unsigned char>(rd());
  b[6] = (b[6] & 0x0f) | 0x40; b[8] = (b[8] & 0x3f) | 0x80;
  char s[37];
  std::snprintf(s,sizeof s,"%02x%02x%02x%02x-%02x%02x-%02x%02x-%02x%02x-%02x%02x%02x%02x%02x%02x",
    b[0],b[1],b[2],b[3],b[4],b[5],b[6],b[7],b[8],b[9],b[10],b[11],b[12],b[13],b[14],b[15]);
  return s;
}
bool valid_room(const std::string& s) {
  return !s.empty() && s.size()<=32 && std::all_of(s.begin(),s.end(),[](unsigned char c){
    return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='-'||c=='_'; });
}
// Count UTF-8 scalars and reject malformed UTF-8/control scalars (serde String is UTF-8).
bool valid_name(const std::string& s) {
  size_t count=0; bool nonspace=false;
  for(size_t i=0;i<s.size();) {
    unsigned char c=s[i]; uint32_t cp=0; size_t n=0;
    if(c<0x80){cp=c;n=1;} else if(c>=0xc2&&c<=0xdf){cp=c&31;n=2;}
    else if(c>=0xe0&&c<=0xef){cp=c&15;n=3;}
    else if(c>=0xf0&&c<=0xf4){cp=c&7;n=4;} else return false;
    if(i+n>s.size()) return false;
    for(size_t j=1;j<n;++j){unsigned char d=s[i+j];if((d&0xc0)!=0x80)return false;cp=(cp<<6)|(d&63);}
    if((n==2&&cp<0x80)||(n==3&&cp<0x800)||(n==4&&cp<0x10000)||cp>0x10ffff||(cp>=0xd800&&cp<=0xdfff))return false;
    if(cp<32 || (cp>=0x7f&&cp<=0x9f)) return false;
    if(cp!=' ' && cp!='\t' && cp!='\n' && cp!='\r' && cp!=0xa0) nonspace=true;
    ++count;i+=n;
  }
  return nonspace && count<=24;
}
static bool valid_message_text(const std::string& s) {
  for(size_t i=0;i<s.size();) {
    unsigned char c=s[i]; uint32_t cp=0; size_t n=0;
    if(c<0x80){cp=c;n=1;} else if(c>=0xc2&&c<=0xdf){cp=c&31;n=2;}
    else if(c>=0xe0&&c<=0xef){cp=c&15;n=3;}
    else if(c>=0xf0&&c<=0xf4){cp=c&7;n=4;} else return false;
    if(i+n>s.size()) return false;
    for(size_t j=1;j<n;++j){unsigned char d=s[i+j];if((d&0xc0)!=0x80)return false;cp=(cp<<6)|(d&63);}
    if((n==2&&cp<0x80)||(n==3&&cp<0x800)||(n==4&&cp<0x10000)||cp>0x10ffff||
       (cp>=0xd800&&cp<=0xdfff)||cp<32||(cp>=0x7f&&cp<=0x9f))return false;
    i+=n;
  }
  return true;
}
void World::emit(WorldEvent e) { if(sink_) try {sink_->on_world_event(e);} catch(...) {} }
std::optional<std::string> World::reserve(const std::string& room,const std::string& name,std::string& error) {
  if(players_.size()>=max_players){error="server_full";return std::nullopt;}
  size_t count=0;for(auto& [_,p]:players_) if(p.room==room)++count;
  if(count>=room_capacity){error="room_full";return std::nullopt;}
  Player p; p.id=uuid_v4();p.room=room;p.name=name;p.name_key=name_key(name);
  auto id=p.id;players_.emplace(id,std::move(p));return id;
}
std::string World::reserve(const std::string& room,const std::string& name,std::string& id,int) {
  std::string error;auto result=reserve(room,name,error);if(result)id=*result;return error;
}
void World::broadcast(const std::string& room,const std::string& subject,const Json& event) {
  for(auto& [id,p]:players_) if(id!=subject&&p.active&&p.room==room) {
    if(p.events.size()>=event_backlog)p.backlog_exceeded=true;else p.events.push_back(event);
  }
}
std::string World::activate(const std::string& id) {
  auto it=players_.find(id);if(it==players_.end())return "unknown_player";
  auto& p=it->second;if(p.active)return "already_active";
  p.active=true;p.last_input=Clock::now();
  if(engine_airport_)p.authority.grant(*engine_airport_,p.last_input);
  broadcast(p.room,id,{{"type","player_joined"},{"tick",tick_},{"id",id},{"name",p.name}});
  emit({WorldEvent::Kind::joined,p.room,id,p.name,"",tick_});return {};
}
std::string World::input(const std::string& id,uint64_t seq,float x,float y) {
  if(!std::isfinite(x)||!std::isfinite(y)||std::abs(x)>1||std::abs(y)>1)return "invalid_input";
  if(seq>max_seq)return "invalid_sequence";
  auto it=players_.find(id);if(it==players_.end()||!it->second.active)return "unknown_player";
  auto& p=it->second;if(seq<=p.received_seq)return "stale_input";
  float length=std::max(1.0f,std::hypot(x,y));p.dx=x/length;p.dy=y/length;
  p.received_seq=seq;p.last_input=Clock::now();return {};
}
std::string World::respawn(const std::string& id,uint64_t seq) {
  if(seq>max_seq)return "invalid_sequence";
  auto it=players_.find(id);if(it==players_.end()||!it->second.active)return "unknown_player";
  auto& p=it->second;if(seq<=p.received_seq)return "stale_respawn";
  if(p.spawn_epoch==UINT32_MAX)return "respawn_limit";
  p.received_seq=p.ack_seq=p.respawn_seq=seq;++p.spawn_epoch;
  p.x=p.y=p.dx=p.dy=0;p.last_input=Clock::now();
  if(engine_airport_){p.pose=*engine_airport_;p.authority.grant(*engine_airport_,p.last_input);}  // destination chosen by the server
  emit({WorldEvent::Kind::respawn,p.room,id,p.name,"",tick_,seq,p.spawn_epoch});return {};
}
std::string World::pose(const std::string& id,uint64_t seq,const EnginePose& pose) {
  if(!valid_pose(pose))return "invalid_pose";
  if(seq>max_seq)return "invalid_sequence";
  auto it=players_.find(id);if(it==players_.end()||!it->second.active)return "unknown_player";
  auto& p=it->second;if(p.version<5)return "invalid_message";
  if(seq<=p.pose_seq)return "stale_pose";
  p.pose_seq=seq;p.last_input=Clock::now();
  if(check_pose(p,pose))p.pose=pose;
  return {};
}
bool World::check_pose(Player& p,const EnginePose& pose) {
  if(pose_policy_==PosePolicy::off)return true;
  auto now=Clock::now();
  auto verdict=p.authority.check(pose,now,max_speed_);
  if(verdict.plausible)return true;
  const bool reject=pose_policy_==PosePolicy::enforce;
  if(!reject)p.authority.rebase(pose,now,max_speed_);
  if(sink_&&now-p.last_violation>=std::chrono::seconds(1)){
    p.last_violation=now;
    try {sink_->on_pose_violation(p.room,p.id,verdict.distance,verdict.allowed,reject);} catch(...) {}
  }
  return !reject;
}
bool World::push(const std::string& room,const std::string& id,uint32_t min_version,Json message) {
  auto it=players_.find(id);
  if(it==players_.end()||!it->second.active||it->second.room!=room||it->second.version<min_version)return false;
  auto& p=it->second;
  if(p.events.size()>=event_backlog){p.backlog_exceeded=true;return false;}
  p.events.push_back(std::move(message));return true;
}
bool World::kick(const std::string& id) {
  auto it=players_.find(id);if(it==players_.end()||!it->second.active||it->second.kicked)return false;
  it->second.kicked=true;return true;
}
void World::grant_move(const std::string& id,const EnginePose& target) {
  auto it=players_.find(id);if(it!=players_.end())it->second.authority.grant(target,Clock::now());
}
void World::set_version(const std::string& id,uint32_t version) {
  auto it=players_.find(id);if(it!=players_.end())it->second.version=version;
}
bool World::gamemode_message(const std::string& room,const std::string& id,const std::string& text) {
  auto it=players_.find(id);
  if(it==players_.end()||!it->second.active||it->second.room!=room||it->second.version<6)return false;
  if(text.empty()||text.size()>256||!valid_message_text(text))return false;
  auto& p=it->second;
  if(p.events.size()>=event_backlog){p.backlog_exceeded=true;return false;}
  p.events.push_back({{"type","gamemode_message"},{"tick",tick_},{"text",text}});
  return true;
}
std::optional<Player> World::remove(const std::string& id,const std::string& reason) {
  auto it=players_.find(id);if(it==players_.end())return std::nullopt;
  Player p=std::move(it->second);players_.erase(it);
  if(auto room=shared_.find(p.room);room!=shared_.end()) {
    room->second.forget(id);
    drain_entity_events(room->second);
    if(!pinned_.count(p.room)&&std::none_of(players_.begin(),players_.end(),[&](const auto& o){return o.second.room==p.room;}))
      shared_.erase(room);
  }
  if(p.active){broadcast(p.room,id,{{"type","player_left"},{"tick",tick_},{"id",id},{"reason",reason}});
    emit({WorldEvent::Kind::left,p.room,id,p.name,reason,tick_});}
  return p;
}
void World::step() {
  ++tick_;auto now=Clock::now();
  for(auto& [_,p]:players_){
    if(now-p.last_input>std::chrono::milliseconds(250))p.dx=p.dy=0;
    p.x=std::clamp(p.x+p.dx*0.4f,-10000.0f,10000.0f);
    p.y=std::clamp(p.y+p.dy*0.4f,-10000.0f,10000.0f);p.ack_seq=p.received_seq;
  }
  if(tick_%5==0) {  // owners and ambient hosts, 4 times per second
    std::map<std::string,std::vector<SharedPlayer>> rooms;
    for(auto& [id,p]:players_) if(p.active&&p.pose&&p.version>=8)
      rooms[p.room].push_back({id,p.pose->x,p.pose->y,p.pose->z,p.can_own});
    for(auto& [name,room]:shared_) room.assign(rooms[name]);
  }
  for(auto& [_,room]:shared_) drain_entity_events(room);
}
std::vector<Json> World::outbound(const std::string& id,std::string& error) {
  auto it=players_.find(id);if(it==players_.end()||!it->second.active){error="unknown_player";return {};}
  auto& p=it->second;if(p.kicked){error="kicked";return {};}
  if(p.backlog_exceeded){error="event_backlog";return {};}
  std::vector<Json> out;
  if(p.version>=8) {
    auto& room=shared(p.room);
    // Clients require ticks that never go back, and the queued events below are older.
    const uint64_t tick=p.events.empty()?tick_:p.events.front().value("tick",tick_);
    if(p.world_seen!=room.revision()) {
      p.world_seen=room.revision();
      out.push_back({{"type","world"},{"tick",tick},{"revision",room.revision()},{"settings",room.settings(Clock::now())},
        {"ambient_host",room.ambient_host(id)}});
    }
    if(p.pose) for(auto& m:room.stream({id,p.pose->x,p.pose->y,p.pose->z,p.can_own},tick,tick_%2==0)) out.push_back(std::move(m));
  }
  // After the world: a script's message about a change finds it already applied.
  while(!p.events.empty()){out.push_back(std::move(p.events.front()));p.events.pop_front();}
  const bool limited=p.version>=8&&stream_radius_>0&&p.pose;
  std::vector<Json> roster;
  for(auto& [other_id,other]:players_) if(other.active&&other.room==p.room) {
    const bool far=limited&&other_id!=id&&other.pose&&std::hypot(other.pose->x-p.pose->x,other.pose->y-p.pose->y)>stream_radius_;
    roster.push_back(other.state(p.version,far));
  }
  out.push_back({{"type","snapshot"},{"tick",tick_},{"players",roster}});return out;
}
SharedRoom& World::shared(const std::string& name) {
  auto it=shared_.find(name);
  if(it==shared_.end()) {
    it=shared_.emplace(name,SharedRoom(name)).first;
    auto d=room_defaults_.find(name);
    if(d==room_defaults_.end())d=room_defaults_.find("");
    if(d!=room_defaults_.end())it->second.set(d->second,Clock::now());
  }
  return it->second;
}
bool World::pin_shared(const std::string& room) {
  if(!valid_room(room)||(!pinned_.count(room)&&pinned_.size()>=256))return false;
  pinned_.insert(room);return true;
}
std::string World::set_room_defaults(const std::string& room,const Json& settings) {
  if(!room.empty()&&!valid_room(room))return "invalid_room";
  SharedRoom probe(room);
  auto error=probe.set(settings,Clock::now());
  if(error.empty())room_defaults_[room]=settings;
  return error;
}
void World::drain_entity_events(SharedRoom& room) {
  for(auto& e:room.take_events()) if(sink_) try {sink_->on_entity_event(e);} catch(...) {}
}
void World::set_identified(const std::string& id) {
  auto it=players_.find(id);if(it!=players_.end())it->second.identified=true;
}
void World::set_can_own(const std::string& id,bool value) {
  auto it=players_.find(id);if(it!=players_.end())it->second.can_own=value;
}
std::string World::entity_state(const std::string& id,const Json& states) {
  auto it=players_.find(id);if(it==players_.end()||!it->second.active)return "unknown_player";
  if(it->second.version<8||!states.is_array()||states.size()>32)return "invalid_message";
  auto& room=shared(it->second.room);
  for(const auto& s:states) if(auto error=room.owner_state(id,s);!error.empty())return error;
  it->second.last_input=Clock::now();
  return {};
}
std::string World::entity_damage(const std::string& id,std::uint64_t entity,int amount) {
  auto it=players_.find(id);if(it==players_.end()||!it->second.active)return "unknown_player";
  auto& p=it->second;
  if(p.version<8)return "invalid_message";
  if(!p.pose)return {};
  const SharedPlayer from{id,p.pose->x,p.pose->y,p.pose->z,p.can_own};
  // The entity may have just been removed or streamed out: not the client's fault.
  return shared(p.room).damage(entity,amount,id,&from)=="invalid_damage"?"invalid_message":"";
}
std::string World::ambient(const std::string& id,const Json& message) {
  auto it=players_.find(id);if(it==players_.end()||!it->second.active)return "unknown_player";
  auto& p=it->second;
  if(p.version<8)return "invalid_message";
  Json ack;
  auto error=shared(p.room).offer(id,message,ack);
  if(!error.empty())return error;
  ack["tick"]=tick_;
  push(p.room,id,8,std::move(ack));
  return {};
}
std::string World::player_damage(const std::string& id,const std::string& target,int amount) {
  auto it=players_.find(id);if(it==players_.end()||!it->second.active)return "unknown_player";
  auto& p=it->second;
  if(p.version<8)return "invalid_message";
  auto to=players_.find(target);
  if(target==id||to==players_.end()||!to->second.active||to->second.room!=p.room||!shared(p.room).allows_pvp())return {};
  const auto now=Clock::now();
  if(now-p.damage_window>=std::chrono::seconds(1)){p.damage_window=now;p.damage_sent=0;}
  amount=std::min(amount,max_damage_per_second-p.damage_sent);
  if(amount<=0||!p.pose||!to->second.pose)return {};
  const auto& a=*p.pose;const auto& b=*to->second.pose;
  if(std::hypot(a.x-b.x,a.y-b.y,a.z-b.z)>damage_radius)return {};
  p.damage_sent+=amount;
  if(push(p.room,target,8,{{"type","player_damage"},{"tick",tick_},{"from",id},{"amount",amount}})&&sink_)
    try {sink_->on_player_damage(p.room,id,target,amount);} catch(...) {}
  return {};
}
std::size_t World::broadcast_v8(const std::string& room,const Json& message) {
  std::size_t n=0;
  for(auto& [id,p]:players_)if(p.active&&p.room==room&&p.version>=8)n+=push(room,id,8,message);
  return n;
}
std::vector<std::string> World::find_names(const std::string& key) const {
  std::vector<std::string> out;
  for(auto& [id,p]:players_)if(p.name_key==key)out.push_back(id);
  return out;
}
size_t World::rooms() const {std::set<std::string> r;for(auto& [_,p]:players_)r.insert(p.room);return r.size();}
size_t World::visible_in_room(const std::string& room) const {size_t n=0;for(auto& [_,p]:players_)if(p.active&&p.room==room)++n;return n;}
}
