// Gerado por tools/build_native_catalog.py; nao editar.
// Names and parameters: GTA VI NativeDB from ScriptHook VI (https://github.com/modpapi/scripthook-vi, 505c54aa90cecba32b4bcf3b325e5c89a20ca0d6), CC BY 4.0, subset and
// converted. Not confirmed by VITA unless docs/developers says so.
namespace Vita.Server;

/// <summary>Native hashes of build e95020b2, by namespace. Use with Player.CallNativeAsync; details in docs/developers/natives.html.</summary>
public static class NativeHash
{
    public static class AICOVERPOINT
    {
        /// <summary>(long any0, long any1, long any2, long any3, struct ref4, long any5, long any6, long any7, struct ref8, long any9, long any10, long any11, struct ref12, long any13, long any14, long ped) : void. Name: corroborated.</summary>
        public const ulong TASK_ENTER_COVER = 0x5192505eb68d5fdd;
    }
    public static class AITRANSPORT
    {
        /// <summary>(Entity transportEntity, int flagId) : bool. Name: corroborated.</summary>
        public const ulong GET_TRANSPORT_CONFIG_FLAG = 0x33e332430c7d36d3;
        /// <summary>(Ped ped, Entity transportEntity, bool p2) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_ENTERING_TRANSPORT = 0xf403ff699e619c67;
        /// <summary>(Ped ped, Entity transportEntity) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_EXITING_TRANSPORT = 0x9fea8fb799f9c643;
        /// <summary>(Ped ped, int flags) : void. Name: corroborated.</summary>
        public const ulong SET_PED_OFF_TRANSPORT_SEAT = 0xbcfac802777927c5;
        /// <summary>(Entity transportEntity, int flagId, bool value) : void. Name: corroborated.</summary>
        public const ulong SET_TRANSPORT_CONFIG_FLAG = 0xd9ccaff54577e7de;
        /// <summary>(struct args) : void. Name: corroborated.</summary>
        public const ulong TASK_ENTER_TRANSPORT = 0x77d63490511c522f;
        /// <summary>(struct args) : void. Name: corroborated.</summary>
        public const ulong TASK_EXIT_TRANSPORT = 0xb77087c73d8c5a47;
        /// <summary>(Ped ped) : void. Name: guide.</summary>
        public const ulong _CLEAR_ALL_SEAT_PREFERENCE_SLOTS = 0x6dd87725a9c60415;
        /// <summary>(Entity transportEntity, int seatIndex) : Ped. Name: guide.</summary>
        public const ulong _GET_PED_IN_TRANSPORT_SEAT = 0xe5c12aea0013b4f5;
        /// <summary>(Ped ped, Entity transportEntity) : bool. Name: guide.</summary>
        public const ulong _IS_PED_ON_TRANSPORT_ENTITY = 0x1231ff17ea610a49;
        /// <summary>(Entity transportEntity, int seatIndex) : bool. Name: guide.</summary>
        public const ulong _IS_TRANSPORT_SEAT_OCCUPIED = 0xc2f89ce1d1d1f9fd;
        /// <summary>(Ped ped, Entity transportEntity, int preferenceSlot, int p3, int seatIndex) : void. Name: guide.</summary>
        public const ulong _SET_PED_USE_TRANSPORT_SEAT_PREFERENCE = 0x8d7698a948f860b3;
    }
    public static class ANIMSCENE
    {
        /// <summary>(Entity entity, int animScene, Entity entity2) : bool. Name: guide-order-conflict.</summary>
        public const ulong IS_ENTITY_PLAYING_ANIM_SCENE = 0x44f20b4ec549384f;
        /// <summary>(Ped ped, int archetype) : int. Name: guide.</summary>
        public const ulong _SET_BREAKOUT_ARCHETYPE = 0x9aa2150e664d5d1c;
    }
    public static class ATTRIBUTE
    {
        /// <summary>(Ped ped, int attributeIndex) : int. Name: corroborated.</summary>
        public const ulong GET_ATTRIBUTE_RANK = 0xd6fbf21f5b371dc1;
        /// <summary>(Ped ped, int attributeIndex, int newValue) : void. Name: corroborated.</summary>
        public const ulong SET_ATTRIBUTE_BASE_RANK = 0xa2b82b1aa25ed1fd;
    }
    public static class AUDIO
    {
        /// <summary>(int mode) : void. Name: corroborated.</summary>
        public const ulong ACTIVATE_AUDIO_SLOWMO_MODE = 0x45d148872feffa2d;
        /// <summary>(Entity entity, int groupName, float p2) : void. Name: corroborated.</summary>
        public const ulong ADD_ENTITY_TO_AUDIO_MIX_GROUP = 0x6601767feac68c54;
        /// <summary>(int index, Ped ped, int p2) : void. Name: corroborated.</summary>
        public const ulong ADD_PED_TO_CONVERSATION = 0xbbc6a9186a260b43;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong AUDIO_IS_MUSIC_PLAYING = 0xb01105c17ba003c5;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong CANCEL_ALL_POLICE_REPORTS = 0x898f4e904b06f050;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong CLEAR_CONVERSATION_HISTORY = 0xe34e91b0cc2ae07f;
        /// <summary>(int convoRoot) : bool. Name: guide-order-conflict.</summary>
        public const ulong CREATE_NEW_SCRIPTED_CONVERSATION = 0xa8d551a92d36e5f4;
        /// <summary>(int mode) : void. Name: corroborated.</summary>
        public const ulong DEACTIVATE_AUDIO_SLOWMO_MODE = 0x4cd9d3a92239ca2a;
        /// <summary>(Ped ped, bool toggle) : void. Name: guide-order-conflict.</summary>
        public const ulong DISABLE_PED_PAIN_AUDIO = 0x6bf04f17565be3e1;
        /// <summary>(Ped ped, uint (hash) speechNameHash, bool p2) : bool. Name: inferred-medium.</summary>
        public const ulong DOES_CONTEXT_EXIST_FOR_THIS_PED = 0x686575cc36eaaa0c;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong DOES_PLAYER_VEH_HAVE_RADIO = 0x0045375eef69681d;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong ENABLE_STALL_WARNING_SOUNDS = 0x9808304d3ea6f829;
        /// <summary>(Ped ped) : uint (hash). Name: inferred-medium. Needs a script thread: refused.</summary>
        public const ulong GET_AMBIENT_VOICE_NAME_HASH = 0xab0564c417f0a05f;
        /// <summary>(int p0) : int. Name: guide-order-conflict.</summary>
        public const ulong GET_CURRENT_SCRIPTED_CONVERSATION_LINE = 0x76f3d6a5b7fca811;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_MUSIC_PLAYTIME = 0x3bebaf84185f2dc2;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_NUM_UNLOCKED_RADIO_STATIONS = 0xaf1fe2180e9df134;
        /// <summary>() : int. Name: inferred-medium.</summary>
        public const ulong GET_PLAYER_RADIO_STATION_GENRE = 0x0329d4db2fc4c2d5;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_PLAYER_RADIO_STATION_INDEX = 0x3f95236c1750883b;
        /// <summary>(int radioStation) : int. Name: corroborated.</summary>
        public const ulong GET_RADIO_STATION_NAME = 0xfb9357464d7135ea;
        /// <summary>(Ped ped) : bool. Name: guide-order-conflict.</summary>
        public const ulong IS_AMBIENT_SPEECH_DISABLED = 0x95d3c0006cd3d2f6;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_AMBIENT_SPEECH_PLAYING = 0x66f840526f8d374b;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_ANY_SPEECH_PLAYING = 0xa05c61368d6f8dca;
        /// <summary>(int scene) : bool. Name: inferred-medium.</summary>
        public const ulong IS_AUDIO_SCENE_ACTIVE = 0x5bfcb7262f8cf3e0;
        /// <summary>(int newsStory) : bool. Name: guide-order-conflict.</summary>
        public const ulong IS_MISSION_NEWS_STORY_UNLOCKED = 0xa4b4e78b991b640a;
        /// <summary>(int p0, Ped ped, bool p2) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_IN_CURRENT_CONVERSATION = 0xe70bfdf3fb616c80;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_RADIO_RETUNING = 0xb5deb19a5eae58c6;
        /// <summary>(int convoRoot) : bool. Name: corroborated.</summary>
        public const ulong IS_SCRIPTED_CONVERSATION_LOADED = 0x858898c820f2ab41;
        /// <summary>(int p0) : bool. Name: corroborated.</summary>
        public const ulong IS_SCRIPTED_CONVERSATION_PLAYING = 0xd099e30ae1338986;
        /// <summary>(Ped p0) : bool. Name: corroborated.</summary>
        public const ulong IS_SCRIPTED_SPEECH_PLAYING = 0x338f7b0b33655e72;
        /// <summary>(int p0, bool p1, bool p2, bool p3, bool p4) : void. Name: corroborated.</summary>
        public const ulong PAUSE_SCRIPTED_CONVERSATION = 0x9328d4ed7acf5288;
        /// <summary>(Vector3 coords, struct params) : bool. Name: guide-order-conflict.</summary>
        public const ulong PLAY_AMBIENT_SPEECH_FROM_POSITION_NATIVE = 0x12cc81ba129bffe8;
        /// <summary>(Ped ped, int painId, float p2, bool p3, bool isNetwork) : void. Name: guide-order-conflict.</summary>
        public const ulong PLAY_PAIN = 0xfc75a31343651e99;
        /// <summary>(Ped speaker, struct params) : bool. Name: guide-order-conflict.</summary>
        public const ulong PLAY_PED_AMBIENT_SPEECH_NATIVE = 0xd72bdb9d71fb0122;
        /// <summary>() : void. Name: inferred-medium.</summary>
        public const ulong RELEASE_SCRIPT_AUDIO_BANK = 0x1aed1e50f066e3a8;
        /// <summary>(Entity entity, float p1) : void. Name: corroborated.</summary>
        public const ulong REMOVE_ENTITY_FROM_AUDIO_MIX_GROUP = 0x3be0d15fe714b730;
        /// <summary>(int p0) : void. Name: guide-order-conflict.</summary>
        public const ulong RESTART_SCRIPTED_CONVERSATION = 0xe7e736536514d7a2;
        /// <summary>(int zoneName, bool p1, bool p2) : void. Name: corroborated.</summary>
        public const ulong SET_AMBIENT_ZONE_STATE = 0xaff7a1b9425f81a6;
        /// <summary>(int p0, uint (hash) hash1, Entity entity) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_FOR_NULL_CONV_PED = 0x0cc9f90a76d49547;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_HORN_ENABLED = 0xf7a6b2f189297c3e;
        /// <summary>(Ped ped, bool disabled) : void. Name: corroborated.</summary>
        public const ulong SET_IS_SCRIPTED_SPEECH_DISABLED = 0x1ceeaf1d4d21c514;
        /// <summary>(int p0, int i1, Vector3 vec2) : void. Name: corroborated.</summary>
        public const ulong SET_POSITION_FOR_NULL_CONV_PED = 0x0d0f4af9cc1c3939;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_SIREN_BYPASS_MP_DRIVER_CHECK = 0x04d0f85b323d4c0b;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_SIREN_WITH_NO_DRIVER = 0x4691430de010f97c;
        /// <summary>(bool b0, bool p0, bool p1) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_CONVERSATIONS_PERSIST = 0x13832a0ba744c884;
        /// <summary>(Vehicle vehicle) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEH_HAS_NORMAL_RADIO = 0xf407b85ad006f6f0;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong SKIP_RADIO_FORWARD = 0x71d163da92244226;
        /// <summary>(int p0) : void. Name: corroborated.</summary>
        public const ulong SKIP_TO_NEXT_SCRIPTED_CONVERSATION_LINE = 0x859e14ff699c0194;
        /// <summary>(Ped ped, int p1) : void. Name: guide-order-conflict.</summary>
        public const ulong STOP_CURRENT_PLAYING_AMBIENT_SPEECH = 0x90f124f047413f35;
        /// <summary>(Ped ped, int p1) : void. Name: corroborated.</summary>
        public const ulong STOP_CURRENT_PLAYING_SPEECH = 0x907e26f2862d0f19;
        /// <summary>(Ped ped, bool shaking) : void. Name: guide-order-conflict.</summary>
        public const ulong STOP_PED_SPEAKING = 0xaadf1c2c629b28bf;
        /// <summary>(int p0, bool p1, bool p2) : int. Name: corroborated.</summary>
        public const ulong STOP_SCRIPTED_CONVERSATION = 0xacbaa14528621104;
        /// <summary>(int newsStory) : void. Name: corroborated.</summary>
        public const ulong UNLOCK_MISSION_NEWS_STORY = 0xdb74d23e4e9a5483;
        /// <summary>(Ped ped, int p1, uint (hash) hash) : void. Name: inferred-medium.</summary>
        public const ulong USE_FOOTSTEP_SCRIPT_SWEETENERS = 0xae2ebd5ae0226149;
        /// <summary>(int convoRoot) : void. Name: guide.</summary>
        public const ulong _CLEAR_CONVERSATION_HISTORY_FOR_SCRIPTED_CONVERSATION = 0xcadbd4b810aedbd1;
        /// <summary>(Ped speaker, struct params) : uint (hash). Name: guide.</summary>
        public const ulong _CREATE_NEW_SCRIPTED_PED_AMBIENT_SPEECH = 0x9c643b9a8d1b2e3b;
        /// <summary>(Ped ped) : uint (hash). Name: guide.</summary>
        public const ulong _GET_LAST_PLAYED_SPEECH_FOR_PED = 0x897996699400483d;
        /// <summary>(bool p0) : bool. Name: guide.</summary>
        public const ulong _IS_ANY_CONVERSATION_PLAYING = 0x0fe6a1905d353621;
        /// <summary>(Ped ped, bool p1) : bool. Name: guide.</summary>
        public const ulong _IS_PED_IN_ANY_CONVERSATION = 0xee263907ab4e780e;
        /// <summary>(int convoRoot) : bool. Name: guide.</summary>
        public const ulong _IS_SCRIPTED_CONVERSATION_CREATED = 0x282afa82276afb26;
        /// <summary>(int p0) : bool. Name: guide.</summary>
        public const ulong _IS_SCRIPTED_CONVERSION_ONGOING = 0xf5f5e1980fe3a8f1;
        /// <summary>(int scriptedSpeech) : int. Name: guide.</summary>
        public const ulong _PLAY_SOUND_FROM_SCRIPTED_PED_AMBIENT_SPEECH = 0xc38393964e7013ec;
        /// <summary>(Ped ped, int whistleConfig, float value) : void. Name: guide.</summary>
        public const ulong _SET_WHISTLE_CONFIG_FOR_PED = 0x7439640c669c97e5;
        /// <summary>(bool p0, bool p1, bool p2) : void. Name: guide.</summary>
        public const ulong _STOP_ALL_SCRIPTED_CONVERSIONS = 0x4877ac4cc9aa6eb7;
        /// <summary>(uint (hash) eventName) : bool. Name: guide.</summary>
        public const ulong _TRIGGER_MUSIC_EVENT_WITH_HASH = 0x4b2bd70bfa29e6a0;
    }
    public static class CAM
    {
        /// <summary>(int cam, bool p1) : void. Name: corroborated.</summary>
        public const ulong ALLOW_MOTION_BLUR_DECAY = 0xd1fa2ef6bd12a94f;
        /// <summary>(int cam, Entity entity, Vector3 vec2, bool isRelative) : void. Name: corroborated.</summary>
        public const ulong ATTACH_CAM_TO_ENTITY = 0x904f5a6d023f2080;
        /// <summary>(int cam, Ped ped, int boneIndex, Vector3 coords, bool heading) : void. Name: corroborated.</summary>
        public const ulong ATTACH_CAM_TO_PED_BONE = 0xb3fcdb35203e1b5b;
        /// <summary>(uint (hash) camHash, bool p1) : int. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong CREATE_CAMERA = 0x15b993b9a8320786;
        /// <summary>(uint (hash) camHash, Vector3 pos, Vector3 rot, float fov, bool p8, int p9) : int. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong CREATE_CAMERA_WITH_PARAMS = 0xd81d29f467466460;
        /// <summary>(int cam, bool bScriptHostCam) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong DESTROY_CAM = 0x2802aebab1981f49;
        /// <summary>(int cam) : void. Name: corroborated.</summary>
        public const ulong DETACH_CAM = 0x14aa6aa9fa4be224;
        /// <summary>(Ped ped0) : bool. Name: inferred-medium.</summary>
        public const ulong DISABLE_CINEMATIC_SLOW_MO_THIS_UPDATE = 0xdf8b1477d845ec92;
        /// <summary>(int cam) : bool. Name: corroborated.</summary>
        public const ulong DOES_CAM_EXIST = 0x89b028fbeac52ba8;
        /// <summary>(int cam) : Vector3. Name: corroborated.</summary>
        public const ulong GET_CAM_COORD = 0xd560fcbb94ed0ee3;
        /// <summary>(int cam) : float. Name: corroborated.</summary>
        public const ulong GET_CAM_FOV = 0xf594f09f7efe2cd5;
        /// <summary>(int cam, int rotationOrder) : Vector3. Name: corroborated.</summary>
        public const ulong GET_CAM_ROT = 0xdab18776640694a8;
        /// <summary>() : Vector3. Name: corroborated.</summary>
        public const ulong GET_FINAL_RENDERED_CAM_COORD = 0x13d4be90acad1fda;
        /// <summary>() : float. Name: corroborated.</summary>
        public const ulong GET_FINAL_RENDERED_CAM_FOV = 0xe1af7095fb508868;
        /// <summary>(int rotationOrder) : Vector3. Name: corroborated.</summary>
        public const ulong GET_FINAL_RENDERED_CAM_ROT = 0x7a22d9359fd97a42;
        /// <summary>() : Vector3. Name: corroborated.</summary>
        public const ulong GET_GAMEPLAY_CAM_COORD = 0xf467a691a6acdfdf;
        /// <summary>() : float. Name: corroborated.</summary>
        public const ulong GET_GAMEPLAY_CAM_FOV = 0x311391af095691a5;
        /// <summary>() : float. Name: corroborated.</summary>
        public const ulong GET_GAMEPLAY_CAM_RELATIVE_HEADING = 0xfb7667553b540ac9;
        /// <summary>() : float. Name: corroborated.</summary>
        public const ulong GET_GAMEPLAY_CAM_RELATIVE_PITCH = 0x57fc07d866552144;
        /// <summary>(int rotationOrder) : Vector3. Name: corroborated.</summary>
        public const ulong GET_GAMEPLAY_CAM_ROT = 0xa7d6a859fdad2d4a;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_AIM_CAM_ACTIVE = 0x46f61f889670ba90;
        /// <summary>(int cam) : bool. Name: corroborated.</summary>
        public const ulong IS_CAM_ACTIVE = 0xe7ef47199c103381;
        /// <summary>(int cam) : bool. Name: corroborated.</summary>
        public const ulong IS_CAM_INTERPOLATING = 0x55e842d4a87070e3;
        /// <summary>(int cam) : bool. Name: corroborated.</summary>
        public const ulong IS_CAM_RENDERING = 0x3ac92c60bbea0759;
        /// <summary>(int cam) : bool. Name: corroborated.</summary>
        public const ulong IS_CAM_SHAKING = 0x28cdfea6d114bfd4;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_CINEMATIC_CAM_RENDERING = 0xce552407408387f8;
        /// <summary>() : bool. Name: inferred-medium.</summary>
        public const ulong IS_CINEMATIC_CAM_SHAKING = 0xd2e611b48c32dfc7;
        /// <summary>() : bool. Name: inferred-medium.</summary>
        public const ulong IS_CINEMATIC_FIRST_PERSON_VEHICLE_INTERIOR_CAM_RENDERING = 0x7a1b32df74b52d9a;
        /// <summary>() : bool. Name: inferred-medium.</summary>
        public const ulong IS_CINEMATIC_IDLE_CAM_RENDERING = 0xe140157f368c1995;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_FIRST_PERSON_AIM_CAM_ACTIVE = 0xb4913ded09cecb3a;
        /// <summary>(bool p0, bool p1, bool p2) : bool. Name: guide-order-conflict.</summary>
        public const ulong IS_FIRST_PERSON_CAMERA_ACTIVE = 0xe391f2ac5db3e2cb;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_GAMEPLAY_CAM_LOOKING_BEHIND = 0x02fb2a5d701f2db0;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_GAMEPLAY_CAM_RENDERING = 0xb7cb1bed799f158e;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_GAMEPLAY_CAM_SHAKING = 0x5f5b241015b3a0b5;
        /// <summary>() : bool. Name: inferred-medium.</summary>
        public const ulong IS_GAMEPLAY_HINT_ACTIVE = 0xfddc69cd2e8ecc64;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_INTERPOLATING_FROM_SCRIPT_CAMS = 0x138f8ef9daedbe35;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_INTERPOLATING_TO_SCRIPT_CAMS = 0x82beab87bc5462a5;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_SCREEN_FADED_IN = 0x0430b50dc8065bd9;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_SCREEN_FADED_OUT = 0x20d007b80ab8d37f;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_SCREEN_FADING_IN = 0x005d10dbf313339c;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_SCREEN_FADING_OUT = 0x184772fffd0c6410;
        /// <summary>() : bool. Name: inferred-medium.</summary>
        public const ulong IS_SCRIPT_GLOBAL_SHAKING = 0x37fe7726c15c4caf;
        /// <summary>(Vector3 coords, float radius) : bool. Name: corroborated.</summary>
        public const ulong IS_SPHERE_VISIBLE = 0x05d67639d16be4a0;
        /// <summary>(int cam, Vector3 coords) : void. Name: corroborated.</summary>
        public const ulong POINT_CAM_AT_COORD = 0xe3c5bf3d6b74c6cb;
        /// <summary>(int cam, Entity entity, Vector3 vec2, bool p5) : void. Name: corroborated.</summary>
        public const ulong POINT_CAM_AT_ENTITY = 0xf8b2c59e03d79819;
        /// <summary>(int cam, Ped ped, int boneIndex, Vector3 coords, bool p6) : void. Name: inferred-high.</summary>
        public const ulong POINT_CAM_AT_PED_BONE = 0x631c84d85c0a271f;
        /// <summary>(bool render, bool ease, int easeTime, bool p3, bool p4, int renderingFlags) : void. Name: corroborated.</summary>
        public const ulong RENDER_SCRIPT_CAMS = 0x1b6bd1b0ccd7ee98;
        /// <summary>(int cam, bool active) : void. Name: corroborated.</summary>
        public const ulong SET_CAM_ACTIVE = 0x9ec7ff3778d6a435;
        /// <summary>(int camTo, int camFrom, int duration, int easeLocation, int easeRotation) : void. Name: corroborated.</summary>
        public const ulong SET_CAM_ACTIVE_WITH_INTERP = 0x783e537074ea51d6;
        /// <summary>(int cam, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_CAM_CONTROLS_MINI_MAP_HEADING = 0x59ffed67e470c31a;
        /// <summary>(int cam, Vector3 pos, bool b2) : void. Name: corroborated.</summary>
        public const ulong SET_CAM_COORD = 0x611b6219061182be;
        /// <summary>(int cam, float farClip) : void. Name: corroborated.</summary>
        public const ulong SET_CAM_FAR_CLIP = 0x09cfdeeea1cd7e84;
        /// <summary>(int cam, float fieldOfView) : void. Name: corroborated.</summary>
        public const ulong SET_CAM_FOV = 0x77262bd6d89991a6;
        /// <summary>(int cam, float strength) : void. Name: corroborated.</summary>
        public const ulong SET_CAM_MOTION_BLUR_STRENGTH = 0x9be7e061ba0276ec;
        /// <summary>(int cam, float nearClip) : void. Name: corroborated.</summary>
        public const ulong SET_CAM_NEAR_CLIP = 0x8d59ec9b56dbfd7d;
        /// <summary>(int cam, Vector3 pos, Vector3 rot, float fieldOfView, int p8, int graphType1, int graphType2, int rotationOrder, bool p12, bool p13) : void. Name: corroborated.</summary>
        public const ulong SET_CAM_PARAMS = 0x47c2b2f55b844000;
        /// <summary>(int cam, Vector3 rot, int rotationOrder, bool b3) : void. Name: corroborated.</summary>
        public const ulong SET_CAM_ROT = 0xf52878e69c20597e;
        /// <summary>(float amplitude) : void. Name: corroborated.</summary>
        public const ulong SET_GAMEPLAY_CAM_SHAKE_AMPLITUDE = 0x3b5bb7c7a8f1ca0a;
        /// <summary>(int cam, int type, float amplitude) : void. Name: corroborated.</summary>
        public const ulong SHAKE_CAM = 0x2faf2b180658430a;
        /// <summary>(int shakeType, float amount) : void. Name: inferred-high.</summary>
        public const ulong SHAKE_CINEMATIC_CAM = 0x5c4c3ef3514be106;
        /// <summary>(int shakeName, float intensity) : void. Name: corroborated.</summary>
        public const ulong SHAKE_GAMEPLAY_CAM = 0xafadfad6264ce4b9;
        /// <summary>(int cam) : void. Name: corroborated.</summary>
        public const ulong STOP_CAM_POINTING = 0xca838e0e35e4cf5c;
        /// <summary>(int cam, bool p1) : void. Name: corroborated.</summary>
        public const ulong STOP_CAM_SHAKING = 0x8f99eb4f48733b4b;
        /// <summary>(bool p0) : void. Name: corroborated.</summary>
        public const ulong STOP_GAMEPLAY_CAM_SHAKING = 0x6f049a061f21bc2d;
        /// <summary>(bool render, float p1, int p2, bool p3) : void. Name: corroborated.</summary>
        public const ulong STOP_RENDERING_SCRIPT_CAMS_USING_CATCH_UP = 0x30f1aeac73838008;
        /// <summary>(int cameraDictionary) : bool. Name: guide.</summary>
        public const ulong _IS_CAM_DATA_DICT_LOADED = 0x1a708de222f483a5;
        /// <summary>(int cameraDictionary) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _LOAD_CAMERA_DATA_DICT = 0x389bc6be95b2ddb0;
        /// <summary>(Ped ped, bool b1, bool p1) : void. Name: guide.</summary>
        public const ulong _REACTIVATE_PED_HEADSHOT_EXECUTE_SLOWCAM = 0x11c1e06d679085ae;
        /// <summary>(int cam, struct args) : void. Name: guide.</summary>
        public const ulong _SET_CAM_DOF_PARAMS = 0x0b0e404d1b486ba1;
        /// <summary>(int cam, float distance) : void. Name: guide.</summary>
        public const ulong _SET_CAM_FOCUS_DISTANCE = 0xe48a98cdee0cd449;
        /// <summary>(int cameraDictionary) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _UNLOAD_CAMERA_DATA_DICT = 0x6c6c9cd486741bc3;
    }
    public static class CLOCK
    {
        /// <summary>(int hours, int minutes, int seconds) : void. Name: corroborated.</summary>
        public const ulong ADD_TO_CLOCK_TIME = 0x88fe2cc95483dae3;
        /// <summary>(int hour, int minute, int second) : void. Name: corroborated.</summary>
        public const ulong ADVANCE_CLOCK_TIME_TO = 0x1772f4e2fe7b8af5;
        /// <summary>() : int. Name: verified-high.</summary>
        public const ulong GET_CLOCK_DAY_OF_MONTH = 0x3abb7f5a20d02869;
        /// <summary>() : int. Name: verified-medium.</summary>
        public const ulong GET_CLOCK_DAY_OF_WEEK = 0x804cff89b22fd2b3;
        /// <summary>() : int. Name: verified-high.</summary>
        public const ulong GET_CLOCK_HOURS = 0x3d4e6e6637d30df7;
        /// <summary>() : int. Name: verified-high.</summary>
        public const ulong GET_CLOCK_MINUTES = 0x47dc2440b1e9ddce;
        /// <summary>() : int. Name: verified-high.</summary>
        public const ulong GET_CLOCK_MONTH = 0x86154e53d2bb1703;
        /// <summary>() : int. Name: verified-high.</summary>
        public const ulong GET_CLOCK_SECONDS = 0x9d4a0f7f49efe541;
        /// <summary>() : int. Name: verified-high.</summary>
        public const ulong GET_CLOCK_YEAR = 0x73b5b7451ec9235d;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_MILLISECONDS_PER_GAME_MINUTE = 0x9afe13ad1b3472ed;
        /// <summary>(out int month, out int day, out int hour, out int minute, 16 bytes entity4) : void. Name: corroborated.</summary>
        public const ulong GET_POSIX_TIME = 0x587b1baa6fcc752b;
        /// <summary>(bool toggle, bool unused) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong PAUSE_CLOCK = 0x6d40c881b2e5a6f3;
        /// <summary>(int day, int month, int year) : void. Name: corroborated.</summary>
        public const ulong SET_CLOCK_DATE = 0xa9d6be1dfd52cf6d;
        /// <summary>(int hour, int minute, int second, bool b3) : void. Name: verified-high.</summary>
        public const ulong SET_CLOCK_TIME = 0x04d21127c5ad3a60;
        /// <summary>() : int. Name: verified-descriptive.</summary>
        public const ulong VI_GET_CLOCK_EPOCH_SECONDS = 0xed1bc94d87027417;
        /// <summary>(int ms) : void. Name: guide.</summary>
        public const ulong _SET_MILLISECONDS_PER_GAME_MINUTE = 0xb7253097fb1124c7;
    }
    public static class COLLECTABLE
    {
        /// <summary>(uint (hash) collectableCategory, uint (hash) collectableSubcategory) : int. Name: guide.</summary>
        public const ulong _COLLECTABLE_CATEGORY_GET_NUM_COLLECTABLES = 0x9d152bcb9d354824;
        /// <summary>(uint (hash) collectableCategory, uint (hash) collectableSubcategory) : int. Name: guide.</summary>
        public const ulong _COLLECTABLE_CATEGORY_GET_NUM_FOUND = 0x2ff01ea5ab9e37de;
        /// <summary>(uint (hash) collectableCategory, uint (hash) collectableSubcategory) : int. Name: guide.</summary>
        public const ulong _COLLECTABLE_CATEGORY_GET_NUM_TURNED_IN = 0xb6ec5fb8c59a0b7b;
        /// <summary>(uint (hash) collectableItem) : uint (hash). Name: guide.</summary>
        public const ulong _COLLECTABLE_GET_CATEGORY = 0xe5a161098da2ad0d;
        /// <summary>(uint (hash) collectableItem) : int. Name: guide.</summary>
        public const ulong _COLLECTABLE_GET_NUM_FOUND = 0xb2c37e9607c2c225;
        /// <summary>(uint (hash) collectableItem) : int. Name: guide.</summary>
        public const ulong _COLLECTABLE_GET_NUM_TURNED_IN = 0x2bb9115365fc0dd5;
        /// <summary>(uint (hash) collectableItem) : uint (hash). Name: guide.</summary>
        public const ulong _COLLECTABLE_GET_SUBCATEGORY = 0x99a897b09fad4b21;
        /// <summary>(uint (hash) collectableItem, int amount) : void. Name: guide.</summary>
        public const ulong _COLLECTABLE_INCREMENT_NUM_FOUND = 0x0c793668c159d1a9;
    }
    public static class DATABINDING
    {
        /// <summary>(int p0) : int. Name: guide-order-conflict.</summary>
        public const ulong DATABINDING_READ_INT = 0x7da68aeda8f87b28;
        /// <summary>(int p0, uint (hash) p1, bool p2) : uint (hash). Name: guide.</summary>
        public const ulong _DATABINDING_ADD_DATA_BOOL_BY_HASH = 0xd1358f29436a2c51;
        /// <summary>(int p0, uint (hash) p1) : uint (hash). Name: guide.</summary>
        public const ulong _DATABINDING_ADD_DATA_CONTAINER_BY_HASH = 0xa4497da86744ebcb;
        /// <summary>(string p0, uint (hash) p1) : uint (hash). Name: guide.</summary>
        public const ulong _DATABINDING_ADD_DATA_CONTAINER_FROM_PATH_BY_HASH = 0x8717141b28246b54;
        /// <summary>(int p0, uint (hash) p1, int p2) : uint (hash). Name: guide.</summary>
        public const ulong _DATABINDING_ADD_DATA_INT_BY_HASH = 0x0bcaf521d9806ad8;
        /// <summary>(int p0) : bool. Name: guide.</summary>
        public const ulong _DATABINDING_READ_DATA_BOOL = 0x92832914a11042b4;
        /// <summary>(uint (hash) entryId) : void. Name: guide.</summary>
        public const ulong _DATABINDING_REMOVE_DATA_ENTRY = 0xfabe0d25f5166c72;
        /// <summary>(int p0, bool p1) : void. Name: guide.</summary>
        public const ulong _DATABINDING_WRITE_DATA_BOOL = 0x6efb988f547774b4;
        /// <summary>(int p0, float p1) : void. Name: guide.</summary>
        public const ulong _DATABINDING_WRITE_DATA_FLOAT = 0x14ea256c20afb413;
        /// <summary>(int p0, int p1) : void. Name: guide.</summary>
        public const ulong _DATABINDING_WRITE_DATA_INT = 0xc8994726cca3c094;
    }
    public static class DATAFILE
    {
        /// <summary>(int fileHandle) : bool. Name: corroborated.</summary>
        public const ulong PARSEDDATA_IS_FILE_LOADED = 0x2b9fd3899fc53ca0;
        /// <summary>(int p0, int p1) : int. Name: guide.</summary>
        public const ulong _PARSEDDATA_GET_NUM_CHILDREN = 0xae6a18549414e972;
        /// <summary>(uint (hash) p0) : int. Name: guide.</summary>
        public const ulong _PARSEDDATA_LOAD_FILE_HASH = 0xa0ea9d0d2682726f;
        /// <summary>(int fileHandle) : void. Name: guide.</summary>
        public const ulong _PARSEDDATA_UNLOAD_FILE = 0x3fa07e46ed6a980f;
    }
    public static class DEBUG
    {
        /// <summary>(bool b0) : void. Name: verified-medium.</summary>
        public const ulong PRINTBOOL = 0x62632aec5980f4fc;
        /// <summary>(float f0) : void. Name: verified-medium.</summary>
        public const ulong PRINTFLOAT = 0x9610ea9c780ffa36;
        /// <summary>(int i0) : void. Name: verified-medium.</summary>
        public const ulong PRINTINT = 0xcf25848518d1dcb4;
        /// <summary>(string str0) : void. Name: verified-medium.</summary>
        public const ulong PRINTSTRING = 0x5b0f1f5a271c2dd5;
        /// <summary>(Vector3 vec0) : void. Name: verified-medium.</summary>
        public const ulong PRINTVECTOR = 0xbf463411dc335470;
        /// <summary>(int i0) : void. Name: verified-deny.</summary>
        public const ulong VI_CRASH_NOW_INT = 0x8ff02ddb3d89c6be;
        /// <summary>(string str0) : void. Name: verified-deny.</summary>
        public const ulong VI_CRASH_NOW_STRING = 0x2f379aa0f02c1306;
    }
    public static class DECORATOR
    {
        /// <summary>(Entity entity, int propertyName) : bool. Name: corroborated.</summary>
        public const ulong DECOR_EXIST_ON = 0xcb9b2320262e3240;
        /// <summary>(Entity entity, int propertyName) : bool. Name: corroborated.</summary>
        public const ulong DECOR_GET_BOOL = 0x8e544e68210c0e4f;
        /// <summary>(Entity entity, int propertyName) : int. Name: corroborated.</summary>
        public const ulong DECOR_GET_INT = 0x889d0264bb249d8d;
        /// <summary>(int propertyName, int type) : bool. Name: corroborated.</summary>
        public const ulong DECOR_IS_REGISTERED_AS_TYPE = 0x3f960d8d8dcaad87;
        /// <summary>(int propertyName, int type) : void. Name: corroborated.</summary>
        public const ulong DECOR_REGISTER = 0xb1c3c94cf4dac29b;
        /// <summary>() : void. Name: inferred-medium.</summary>
        public const ulong DECOR_REGISTER_LOCK = 0x973e4d2e393ff19e;
        /// <summary>(Entity entity, int propertyName) : bool. Name: corroborated.</summary>
        public const ulong DECOR_REMOVE = 0x85f775e2d4580a78;
        /// <summary>(Entity entity, int propertyName, bool value) : bool. Name: guide-order-conflict.</summary>
        public const ulong DECOR_SET_BOOL = 0x64e3c88d01d91b9f;
        /// <summary>(Entity entity, int propertyName, int value) : bool. Name: guide-order-conflict.</summary>
        public const ulong DECOR_SET_INT = 0xad59f6f01770b280;
        /// <summary>(Entity entity, int propertyName, int value) : bool. Name: guide-order-conflict.</summary>
        public const ulong DECOR_SET_STRING = 0x00850203f98e3e5c;
        /// <summary>(Entity entity, int propertyName, int timestamp) : bool. Name: inferred-medium.</summary>
        public const ulong DECOR_SET_TIME = 0xd7b73299bfa908e6;
        /// <summary>(int propertyName, int type, bool isNetworked) : void. Name: guide.</summary>
        public const ulong _DECOR_REGISTER_NETWORKED = 0x7748093dba78c8b0;
    }
    public static class DLC
    {
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong GET_IS_LOADING_SCREEN_ACTIVE = 0x6f9a64f38e2b40a7;
    }
    public static class ENTITY
    {
        /// <summary>(Entity entity, int forceFlags, Vector3 coords, Vector3 off, int boneIndex, bool isDirectionRel, bool ignoreUpVec, bool isForceRel, bool p12, bool p13) : void. Name: corroborated.</summary>
        public const ulong APPLY_FORCE_TO_ENTITY = 0xccc0f63b0ea170a2;
        /// <summary>(Entity entity, int forceType, Vector3 coords, bool p5, bool isDirectionRel, bool isForceRel, bool p8) : void. Name: corroborated.</summary>
        public const ulong APPLY_FORCE_TO_ENTITY_CENTER_OF_MASS = 0xaccb24c8ce258313;
        /// <summary>(Entity entity1, Entity entity2, int boneIndex, Vector3 vec3, Vector3 vec4, bool p9, bool useSoftPinning, bool collision, bool isPed, int vertexIndex) : void. Name: corroborated.</summary>
        public const ulong ATTACH_ENTITY_TO_ENTITY = 0x54f86920946442c7;
        /// <summary>(Entity entity2, int p18) : void. Name: corroborated.</summary>
        public const ulong ATTACH_ENTITY_TO_ENTITY_PHYSICALLY = 0x5e9bcb7e49d65bc3;
        /// <summary>(Entity entity) : void. Name: corroborated.</summary>
        public const ulong CLEAR_ENTITY_LAST_DAMAGE_ENTITY = 0xb23102f044e65382;
        /// <summary>(Vector3 coords, float radius, uint (hash) modelHash, bool b3, bool p5) : void. Name: corroborated.</summary>
        public const ulong CREATE_MODEL_HIDE = 0x04c3bbd9f967b74c;
        /// <summary>(Vector3 coords, float radius, uint (hash) modelHash, bool p5) : void. Name: corroborated.</summary>
        public const ulong CREATE_MODEL_HIDE_EXCLUDING_SCRIPT_OBJECTS = 0x65554e822ec9f6f5;
        /// <summary>(Vector3 coords, float radius, uint (hash) originalModel, uint (hash) newModel, bool p6) : void. Name: corroborated.</summary>
        public const ulong CREATE_MODEL_SWAP = 0xdf490a53ef4dde7c;
        /// <summary>(struct entity) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong DELETE_ENTITY = 0x42e65b68b32c7387;
        /// <summary>(Entity entity, bool dynamic, bool collision) : void. Name: corroborated.</summary>
        public const ulong DETACH_ENTITY = 0x4071352c9b321629;
        /// <summary>(Entity entity) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong DOES_ENTITY_BELONG_TO_THIS_SCRIPT = 0x341ecccd9dd4e67f;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong DOES_ENTITY_EXIST = 0xd1f0e9882bd42914;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong DOES_ENTITY_HAVE_DRAWABLE = 0x5650e9b5dfb780f2;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong DOES_ENTITY_HAVE_PHYSICS = 0x4d5f4ae35aed4c0e;
        /// <summary>(Entity entity, bool p1) : void. Name: corroborated.</summary>
        public const ulong FORCE_ENTITY_AI_AND_ANIMATION_UPDATE = 0xc2b0e577b36169b8;
        /// <summary>(Entity entity, bool toggle) : void. Name: corroborated.</summary>
        public const ulong FREEZE_ENTITY_POSITION = 0x294e68ab82610485;
        /// <summary>(Entity entity) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_CARRIABLE_ENTITY_STATE = 0x3c9102249e6ebdf6;
        /// <summary>(Entity entity) : int. Name: corroborated.</summary>
        public const ulong GET_ENTITY_ALPHA = 0xb050d415e44afe9d;
        /// <summary>(Entity entity, int animDict, int animName) : float. Name: corroborated.</summary>
        public const ulong GET_ENTITY_ANIM_CURRENT_TIME = 0x61d7758c9d8adfc7;
        /// <summary>(Entity entity) : Entity. Name: corroborated.</summary>
        public const ulong GET_ENTITY_ATTACHED_TO = 0x75a99b7ea928ec77;
        /// <summary>(Entity entity, int boneName) : int. Name: corroborated.</summary>
        public const ulong GET_ENTITY_BONE_INDEX_BY_NAME = 0x3893edb145357016;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong GET_ENTITY_CAN_BE_DAMAGED = 0x0d0ffa028a20618c;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong GET_ENTITY_COLLISION_DISABLED = 0xf0ba562555d0522c;
        /// <summary>(Entity entity, bool alive) : Vector3. Name: verified-medium.</summary>
        public const ulong GET_ENTITY_COORDS = 0x6c660bb25792a0f9;
        /// <summary>(Entity entity) : Vector3. Name: corroborated.</summary>
        public const ulong GET_ENTITY_FORWARD_VECTOR = 0xa44f6468dbed263f;
        /// <summary>(Entity entity) : float. Name: corroborated.</summary>
        public const ulong GET_ENTITY_HEADING = 0x91d0aaf83dcf226a;
        /// <summary>(Entity entity) : int. Name: verified-high.</summary>
        public const ulong GET_ENTITY_HEALTH = 0x158c3f087dc97878;
        /// <summary>(Entity entity, Vector3 coords, bool atTop, bool inWorldCoords) : float. Name: corroborated.</summary>
        public const ulong GET_ENTITY_HEIGHT = 0xbb8b4c8ad6921437;
        /// <summary>(Entity entity, bool b1) : float. Name: verified-medium.</summary>
        public const ulong GET_ENTITY_HEIGHT_ABOVE_GROUND = 0x5f709c16f2c4a451;
        /// <summary>(Entity entity) : int. Name: corroborated.</summary>
        public const ulong GET_ENTITY_LOD_DIST = 0xd56b797c20dbf2f3;
        /// <summary>(Entity entity, bool p1) : int. Name: verified-high.</summary>
        public const ulong GET_ENTITY_MAX_HEALTH = 0x92e8f3c3ea28a89f;
        /// <summary>(Entity entity) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_ENTITY_MODEL = 0x6def2c9a2589560c;
        /// <summary>(Entity entity) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_ENTITY_POPULATION_TYPE = 0x492847a4521d779d;
        /// <summary>(Entity entity) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_ENTITY_PROOFS = 0x05ef7715930f2528;
        /// <summary>(Vector3 vec0, out Vector3 x, out float y, out float z, out float w) : void. Name: inferred-medium.</summary>
        public const ulong GET_ENTITY_QUATERNION = 0x2edae1e0ed4ed0a7;
        /// <summary>(Entity entity, int rotationOrder) : Vector3. Name: verified-medium.</summary>
        public const ulong GET_ENTITY_ROTATION = 0x3cd34b701f635079;
        /// <summary>(Vector3 vec0) : Vector3. Name: inferred-medium.</summary>
        public const ulong GET_ENTITY_ROTATION_VELOCITY = 0x9749c5ea51f1fb46;
        /// <summary>(Entity entity) : uint (hash). Name: inferred-high.</summary>
        public const ulong GET_ENTITY_SCRIPT = 0x5b4d4934a2e49b9e;
        /// <summary>(Entity entity) : float. Name: corroborated.</summary>
        public const ulong GET_ENTITY_SPEED = 0x5acc207e04945aef;
        /// <summary>(Vector3 vec0, bool relative) : Vector3. Name: corroborated.</summary>
        public const ulong GET_ENTITY_SPEED_VECTOR = 0x95be623a0d24f67e;
        /// <summary>(Entity entity) : float. Name: corroborated.</summary>
        public const ulong GET_ENTITY_SUBMERGED_LEVEL = 0xc02617ceb5883c08;
        /// <summary>(Entity entity) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_ENTITY_TYPE = 0x5b994b1f68096953;
        /// <summary>(Entity entity) : float. Name: verified-medium.</summary>
        public const ulong GET_ENTITY_UPRIGHT_VALUE = 0xae9f3c41a9c67419;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong GET_IS_ANIMAL = 0x0bab99d665eff0e3;
        /// <summary>(int volume, int itemSet, int entityType, int p3, uint (hash) p4, string p5) : int. Name: corroborated.</summary>
        public const ulong GET_MATCHING_ENTITIES = 0xd6bd37c27b33065e;
        /// <summary>(Entity entity, Vector3 pos) : Vector3. Name: verified-high.</summary>
        public const ulong GET_OFFSET_FROM_ENTITY_GIVEN_WORLD_COORDS = 0xd3651963b68394e5;
        /// <summary>(Entity entity, Vector3 offset) : Vector3. Name: verified-high.</summary>
        public const ulong GET_OFFSET_FROM_ENTITY_IN_WORLD_COORDS = 0x4f1ed7b7e7660cd7;
        /// <summary>(Entity entity, int boneIndex) : Vector3. Name: corroborated.</summary>
        public const ulong GET_WORLD_POSITION_OF_ENTITY_BONE = 0xcb97e35a7d305af1;
        /// <summary>(Entity entity, uint (hash) actionHash) : bool. Name: corroborated.</summary>
        public const ulong HAS_ANIM_EVENT_FIRED = 0xbfa0b5f8a7ae33b7;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong HAS_COLLISION_LOADED_AROUND_ENTITY = 0xad4630a3414e9ff6;
        /// <summary>(Vector3 vec0) : bool. Name: corroborated.</summary>
        public const ulong HAS_COLLISION_LOADED_AROUND_POSITION = 0xec63ba54940423b9;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong HAS_ENTITY_BEEN_DAMAGED_BY_ANY_OBJECT = 0x7f32dc598c4489c7;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong HAS_ENTITY_BEEN_DAMAGED_BY_ANY_PED = 0xd2ad278166cb163b;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong HAS_ENTITY_BEEN_DAMAGED_BY_ANY_VEHICLE = 0x219a3bdc96a283d9;
        /// <summary>(Entity entity1, Entity entity2, bool p2, bool p3) : bool. Name: corroborated.</summary>
        public const ulong HAS_ENTITY_BEEN_DAMAGED_BY_ENTITY = 0xeebc537984918413;
        /// <summary>(Entity entity, Vector3 coords, bool b2, bool flags) : bool. Name: corroborated.</summary>
        public const ulong HAS_ENTITY_CLEAR_LOS_TO_COORD = 0x394591b3f36240b7;
        /// <summary>(Entity entity1, Entity entity2, bool b2, bool traceType) : bool. Name: corroborated.</summary>
        public const ulong HAS_ENTITY_CLEAR_LOS_TO_ENTITY = 0xd2dc5e5303200848;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong HAS_ENTITY_COLLIDED_WITH_ANYTHING = 0x38b06f0020e78ae1;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_AN_OBJECT = 0x5c8a0210f5d85ab9;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_ATTACHED = 0x40a63f48119529c5;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_ATTACHED_TO_ANY_OBJECT = 0x870fe54ccf93e09e;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_ATTACHED_TO_ANY_PED = 0x12d3576537beeac2;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_ATTACHED_TO_ANY_VEHICLE = 0xd18c98b6ed2091f2;
        /// <summary>(Entity from, Entity to) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_ATTACHED_TO_ENTITY = 0x6b68fac1eab5c3ad;
        /// <summary>(Entity entity, Vector3 vec1, Vector3 vec2, bool p7, bool p8, int p9) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_AT_COORD = 0xfd16b8e7a1a7cbd9;
        /// <summary>(Entity entity1, Entity entity2, Vector3 vec2, bool p5, bool p6, int p7) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_AT_ENTITY = 0x7c85d8093fa80fd4;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_A_MISSION_ENTITY = 0xb24b442eec7e6f09;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_A_PED = 0xd225b15a307e896e;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_A_VEHICLE = 0xa03313b33c26950b;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_DEAD = 0x18afb44582a4e077;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_IN_AIR = 0xb68dff497791c813;
        /// <summary>(Entity entity, Vector3 vec1, Vector3 vec2, bool p7, bool p8, int p9) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_IN_AREA = 0xf5e9e6c1f3d9cb3b;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_IN_WATER = 0x53bb98dc221a3eda;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_OCCLUDED = 0x7b9ba9dbebfe7717;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_ON_SCREEN = 0x272487e09ec3ea2a;
        /// <summary>(Entity entity, int animDict, int animName, int taskFlag) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_PLAYING_ANIM = 0x593b6eb7211b62a3;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_STATIC = 0x5f09479e79b97520;
        /// <summary>(Entity entity, Entity targetEntity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_TOUCHING_ENTITY = 0xb3c37bdc65dcfb59;
        /// <summary>(Entity entity, uint (hash) modelHash) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_TOUCHING_MODEL = 0x21468974d51c1437;
        /// <summary>(Entity entity, float angle) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_UPRIGHT = 0x2b04d9a709095027;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_UPSIDEDOWN = 0xbe5526b5ef621c25;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_VISIBLE = 0x805bfb3500369134;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_VISIBLE_TO_SCRIPT = 0x1880cde50dec38db;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_WAITING_FOR_WORLD_COLLISION = 0x23ceee22a1e33d17;
        /// <summary>(int p0) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong IS_MAP_ENTITY_PINNED = 0x6ab078f6e00bbe28;
        /// <summary>(uint (hash) modelHash, Vector3 coords, int flags) : int. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong PIN_CLOSEST_MAP_ENTITY = 0x75b661ad90cf97da;
        /// <summary>(Entity entity, bool p1) : bool. Name: corroborated.</summary>
        public const ulong PLACE_ENTITY_ON_GROUND_PROPERLY = 0x6188d2d66a786ec4;
        /// <summary>(Vector3 coords, float radius, uint (hash) modelHash, bool p5) : void. Name: corroborated.</summary>
        public const ulong REMOVE_MODEL_HIDE = 0x8909dec5c0c7567a;
        /// <summary>(Vector3 coords, float radius, uint (hash) originalModel, uint (hash) newModel, bool p6) : void. Name: corroborated.</summary>
        public const ulong REMOVE_MODEL_SWAP = 0x5eb347e87db1e3d9;
        /// <summary>(Entity entity) : void. Name: corroborated.</summary>
        public const ulong RESET_ENTITY_ALPHA = 0xb88626548bb4610b;
        /// <summary>(Entity entity, uint (hash) lootTable) : bool. Name: corroborated.</summary>
        public const ulong SCRIPT_OVERRIDE_ENTITY_LOOT_TABLE_PERMANENT = 0xa1f17a1773fc3294;
        /// <summary>(Entity entity, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_CAN_AUTO_VAULT_ON_ENTITY = 0x057706287f9b98bb;
        /// <summary>(Entity entity, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_CAN_CLIMB_ON_ENTITY = 0xf706c3b3db512d59;
        /// <summary>(Entity entity, int alphaLevel, bool skin) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_ALPHA = 0xe2618458f20896d4;
        /// <summary>(Entity entity, Vector3 coords) : void. Name: inferred-medium.</summary>
        public const ulong SET_ENTITY_ANGULAR_VELOCITY = 0x6c024422f1cac1ea;
        /// <summary>(Entity entity, bool bScriptHostObject, bool bGrabFromOtherScript) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong SET_ENTITY_AS_MISSION_ENTITY = 0xf7d1a79123e63d77;
        /// <summary>(struct entity) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_AS_NO_LONGER_NEEDED = 0xe9d4698bb68e2d07;
        /// <summary>(Entity entity, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_CAN_BE_DAMAGED = 0x46f179e0f2f92add;
        /// <summary>(Entity entity, bool bCanBeDamaged, uint (hash) relGroup) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_CAN_BE_DAMAGED_BY_RELATIONSHIP_GROUP = 0x79b61feaf10e504e;
        /// <summary>(Entity entity, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_CAN_BE_TARGETED_WITHOUT_LOS = 0xd7b2f04892f60cd1;
        /// <summary>(Entity entity, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_ENTITY_CAN_ONLY_BE_DAMAGED_BY_SCRIPT_PARTICIPANTS = 0xbea94c66007c50ac;
        /// <summary>(Entity entity, bool b1, bool toggle, bool keepPhysics) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_COLLISION = 0xf6bac47309907df6;
        /// <summary>(Entity entity, bool toggle, bool keepPhysics) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_COMPLETELY_DISABLE_COLLISION = 0xb7ec78a51fa7f137;
        /// <summary>(Entity entity, Vector3 vec1, bool xAxis, bool yAxis, bool zAxis, bool clearArea, float f6) : void. Name: verified-medium.</summary>
        public const ulong SET_ENTITY_COORDS = 0xf9f5fd94f97bc258;
        /// <summary>(Entity entity, Vector3 vec1, bool xAxis, bool yAxis, bool zAxis, float f5) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_COORDS_NO_OFFSET = 0x53e25c7adc65ccae;
        /// <summary>(Entity entity, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_DYNAMIC = 0x09931cbb0403bb8c;
        /// <summary>(Entity entity, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_HAS_GRAVITY = 0x5ef7c058f31248d7;
        /// <summary>(Entity entity, float heading) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_HEADING = 0xba3b9ae430d463f9;
        /// <summary>(Entity entity, int healthAmount, Entity entityKilledBy, bool b3, bool b4) : void. Name: verified-medium.</summary>
        public const ulong SET_ENTITY_HEALTH = 0x742054ea53d89812;
        /// <summary>(Entity entity, bool toggle) : void. Name: verified-medium.</summary>
        public const ulong SET_ENTITY_INVINCIBLE = 0x3bd903475a3c78c9;
        /// <summary>(Entity entity, bool p1) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_IS_TARGET_PRIORITY = 0xbb34de76f5a2e8f3;
        /// <summary>(Entity entity) : void. Name: inferred-medium.</summary>
        public const ulong SET_ENTITY_LIGHTS = 0x470123d0d1d2baab;
        /// <summary>(Entity entity, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_LOAD_COLLISION_FLAG = 0x12b7f8d164611ce5;
        /// <summary>(Entity entity, int value) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_LOD_DIST = 0x58378840a04bf80f;
        /// <summary>(Entity entity, int value) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_MAX_HEALTH = 0x7a68274ae9918309;
        /// <summary>(Entity entity, float speed) : void. Name: inferred-medium.</summary>
        public const ulong SET_ENTITY_MAX_SPEED = 0x92685101d5f8b3bf;
        /// <summary>(Entity entity, bool p1) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_NOWEAPONDECALS = 0x7c4165e239b1a688;
        /// <summary>(Entity entity1, Entity entity2, bool thisFrameOnly) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_NO_COLLISION_ENTITY = 0x7ddc3c721fc840f9;
        /// <summary>(Entity entity, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_ONLY_DAMAGED_BY_PLAYER = 0xcf6a2bcfb8ca6797;
        /// <summary>(Entity entity, bool p1, uint (hash) relationshipGroup) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_ONLY_DAMAGED_BY_RELATIONSHIP_GROUP = 0x0f522efb93e0955d;
        /// <summary>(Entity entity, int proofsBitset, bool specialFlag) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_PROOFS = 0x9076f4470511f663;
        /// <summary>(Entity entity, Vector3 vec1, int rotationOrder, bool p5) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_ROTATION = 0x0121bbe16337ceb2;
        /// <summary>(Entity entity, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_SHOULD_FREEZE_WAITING_ON_COLLISION = 0x09fd360b8bf34b0c;
        /// <summary>(Entity entity, int state) : void. Name: inferred-medium.</summary>
        public const ulong SET_ENTITY_TRAFFICLIGHT_OVERRIDE = 0xb47b9fed1e77d95e;
        /// <summary>(Entity entity, Vector3 coords) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_VELOCITY = 0x91692e90e3664484;
        /// <summary>(Entity entity, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_ENTITY_VISIBLE = 0x37b27ed0e86b4b03;
        /// <summary>(struct object) : void. Name: corroborated.</summary>
        public const ulong SET_OBJECT_AS_NO_LONGER_NEEDED = 0xa45a5c19c51dd214;
        /// <summary>(struct ped) : void. Name: corroborated.</summary>
        public const ulong SET_PED_AS_NO_LONGER_NEEDED = 0xc9ab631cda6a22bd;
        /// <summary>(struct vehicle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_AS_NO_LONGER_NEEDED = 0xbe729dc69d64058b;
        /// <summary>(Entity entity, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_WAIT_FOR_COLLISIONS_BEFORE_PROBE = 0xc556d3e2be065033;
        /// <summary>(Entity entity, int animation, int animGroup, float p3) : void. Name: corroborated.</summary>
        public const ulong STOP_ENTITY_ANIM = 0x79216ea6879a6e26;
        /// <summary>(Entity entity0, int i1) : Vector3. Name: verified-descriptive.</summary>
        public const ulong VI_GET_ENTITY_BONE_POSITION_PACKED = 0x27306b56b7fa2d4e;
        /// <summary>(uint (hash) entityModelHash, Vector3 coords, bool p4) : bool. Name: corroborated.</summary>
        public const ulong WOULD_ENTITY_BE_OCCLUDED = 0x6c00d67ecab9054d;
        /// <summary>(Entity entity) : void. Name: guide.</summary>
        public const ulong _ADD_ENTITY_TRACKING_TRAILS = 0xafc7210ce526dd54;
        /// <summary>(Entity p0, int waypointRecord, bool bUseSnowOffset, float p3, float p4, bool p5, float p6, float p7, float p8, float p9, bool p10, bool bInit) : bool. Name: guide.</summary>
        public const ulong _CREATE_FOOTPATH_TRAIL = 0xcde1a593d6456087;
        /// <summary>(struct entity) : void. Name: guide.</summary>
        public const ulong _DELETE_CARRIABLE = 0x50e65678f2f24d49;
        /// <summary>(Entity entity) : bool. Name: guide.</summary>
        public const ulong _DOES_THREAD_OWN_THIS_ENTITY = 0xf272ca4d7752933e;
        /// <summary>(Entity entity) : Ped. Name: guide.</summary>
        public const ulong _FIND_ENTITY_LOOTING_PED = 0x3197b0f710d26128;
        /// <summary>(Entity entity) : float. Name: guide.</summary>
        public const ulong _GET_COLLISION_INTENSITY = 0x9ddc7d7b92a7e980;
        /// <summary>(int volume, int itemSet, int entityType) : int. Name: guide.</summary>
        public const ulong _GET_ENTITIES_IN_VOLUME = 0xd0bff476779e8e5e;
        /// <summary>(Vector3 coords, float radius, int itemSet, int p5) : int. Name: guide.</summary>
        public const ulong _GET_ENTITIES_NEAR_POINT = 0xf9ace1e1a64a83b4;
        /// <summary>(Entity entity, int flagId) : bool. Name: guide.</summary>
        public const ulong _GET_ENTITY_CARRYING_FLAG = 0x87a9219d7f7f889b;
        /// <summary>(Vector3 vec0) : Vector3. Name: guide.</summary>
        public const ulong _GET_ENTITY_FORWARD_VECTOR_YX = 0x7704efeb6ca5cf55;
        /// <summary>(Vector3 vec0, out Vector3 minimum, out Vector3 maximum) : void. Name: guide.</summary>
        public const ulong _GET_ENTITY_WORLD_POSITION_OF_DIMENSIONS = 0xe85eaeba0c025659;
        /// <summary>(Entity entity, int boneIndex, bool p2, int p3) : Vector3. Name: guide.</summary>
        public const ulong _GET_HEADING_OF_ENTITY_BONE = 0x8d09b8c0c54c5889;
        /// <summary>(Entity entity) : bool. Name: guide.</summary>
        public const ulong _GET_IS_BIRD = 0x9ed3b6563cb95ab9;
        /// <summary>(Entity entity, int index) : uint (hash). Name: guide.</summary>
        public const ulong _GET_OPTIMAL_CARRY_CONFIG = 0x1b73b694cb0ff758;
        /// <summary>(int p0) : Entity. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _GET_PINNED_MAP_ENTITY = 0x447c2625b8ca1d5b;
        /// <summary>(Entity entity) : bool. Name: guide.</summary>
        public const ulong _IS_ENTITY_FROZEN = 0xa848bff0f7c2b682;
        /// <summary>(Entity entity) : bool. Name: guide.</summary>
        public const ulong _IS_ENTITY_FULLY_LOOTED = 0xfd17a8a9721be166;
        /// <summary>(Entity entity) : bool. Name: guide.</summary>
        public const ulong _IS_ENTITY_ON_TRAIN_TRACK = 0x4b42f2aa7a8534f5;
        /// <summary>(Entity entity) : bool. Name: guide.</summary>
        public const ulong _IS_TRACKED_ENTITY_VISIBLE = 0xd043456d3733248e;
        /// <summary>(Entity entity) : int. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _PIN_MAP_ENTITY = 0xbd3e412c555348bb;
        /// <summary>(Entity entity) : void. Name: guide.</summary>
        public const ulong _REQUEST_ENTITY_VISIBILITY_TRACKING = 0xc5b54e29c0f739e9;
        /// <summary>(Entity entity, bool toggle) : void. Name: guide.</summary>
        public const ulong _SET_CARRIABLE_PICKUP_LIGHT = 0x2142081b5b71b7fe;
        /// <summary>(Entity entity, int flagId, bool value) : void. Name: guide.</summary>
        public const ulong _SET_ENTITY_CARRYING_FLAG = 0x30b8eea2e700ceef;
        /// <summary>(Entity entity, Vector3 vec1, float heading, bool xAxis, bool yAxis, float f5) : void. Name: guide.</summary>
        public const ulong _SET_ENTITY_COORDS_AND_HEADING = 0x41ed1695dfc41002;
        /// <summary>(Entity entity, Vector3 vec1, float heading, bool p5, bool p6, float f5) : void. Name: guide.</summary>
        public const ulong _SET_ENTITY_COORDS_AND_HEADING_NO_OFFSET = 0xa3df0fc3f6e71ca9;
        /// <summary>(Entity entity, bool toggle) : void. Name: guide.</summary>
        public const ulong _SET_ENTITY_DISABLE_FIRE = 0x9d8c4dd8a91f8ca2;
        /// <summary>(Entity entity) : void. Name: guide.</summary>
        public const ulong _SET_ENTITY_FADE_IN = 0xbbfb173656e19306;
        /// <summary>(Entity entity, bool looted) : void. Name: guide.</summary>
        public const ulong _SET_ENTITY_FULLY_LOOTED = 0x700167729430a0c2;
        /// <summary>(Entity entity, bool toggle) : void. Name: guide.</summary>
        public const ulong _SET_ENTITY_LIGHTS_ENABLED = 0xe2f865451423ed79;
        /// <summary>(Entity entity, Vector3 offset) : void. Name: guide.</summary>
        public const ulong _SET_ENTITY_LOCKON_POINT_OFFSET = 0x46014aca5080cf66;
        /// <summary>(Entity entity, Vector3 vec1, Vector3 vec2, bool p7) : void. Name: guide.</summary>
        public const ulong _SET_ENTITY_ROTATION_PARALLEL_TO_LINE = 0xac03f3022ba44764;
        /// <summary>(Entity entity, int tier, bool p2) : void. Name: guide.</summary>
        public const ulong _SET_ENTITY_THREAT_TIER = 0x734164f8b4bc9453;
        /// <summary>(Entity entity, int expressionType, int dofName, float fillState) : void. Name: guide.</summary>
        public const ulong _SET_MATERIAL_FILL_LEVEL_FOR_ENTITY = 0x4d610e569969aa00;
        /// <summary>(int pinId) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _UNPIN_MAP_ENTITY = 0xc812a8a62d46387a;
    }
    public static class EVENT
    {
        /// <summary>(int eventType, Vector3 coords, float radius) : bool. Name: corroborated.</summary>
        public const ulong IS_SHOCKING_EVENT_IN_SPHERE = 0xf9f29cab624b81e9;
        /// <summary>(bool p0) : void. Name: corroborated.</summary>
        public const ulong REMOVE_ALL_SHOCKING_EVENTS = 0xd546f23b2b85e973;
        /// <summary>(uint (hash) eventType, bool p1) : void. Name: corroborated.</summary>
        public const ulong REMOVE_ALL_SHOCKING_EVENTS_OF_TYPE = 0xac7b6f4bee778c22;
        /// <summary>(int event) : bool. Name: corroborated.</summary>
        public const ulong REMOVE_SHOCKING_EVENT = 0xac5cbaa61744c33d;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong REMOVE_SHOCKING_EVENT_SPAWN_BLOCKING_AREAS = 0x9adbdf3a24db6fde;
        /// <summary>(Ped ped, uint (hash) name) : void. Name: corroborated.</summary>
        public const ulong SET_DECISION_MAKER = 0x3224705b751d067e;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong SET_DECISION_MAKER_TO_DEFAULT = 0x7c7049199463a3c7;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong SUPPRESS_SHOCKING_EVENTS_NEXT_FRAME = 0xb1b1b1967b66b052;
        /// <summary>(uint (hash) model, bool p1, bool p2) : void. Name: guide.</summary>
        public const ulong _ADD_MODEL_TO_EVENT_MONITOR = 0x9bb568019f752c95;
        /// <summary>(struct args) : int. Name: guide.</summary>
        public const ulong _CREATE_SHOCKING_EVENT = 0xc465d7b835ecea3c;
        /// <summary>(Ped ped) : void. Name: guide.</summary>
        public const ulong _EVENT_FLUSH_ALL_EVENT_TRACKERS = 0x391e1c575270dbdb;
        /// <summary>(Ped entity, uint (hash) eventType, int p2, int p3) : Entity. Name: guide.</summary>
        public const ulong _EVENT_GET_SOURCE_ENTITY_FROM_EVENT = 0x315a427e7dd5ffe4;
        /// <summary>(Ped entity, uint (hash) eventType, int p2, int p3) : int. Name: guide.</summary>
        public const ulong _EVENT_GET_TIME_SINCE_EVENT = 0x916b012a395823ab;
        /// <summary>(Ped ped, int eventName, int p2) : void. Name: guide.</summary>
        public const ulong _SET_EVENT_TRACKER_FOR_PED = 0xc2c39daf44e1be22;
    }
    public static class FIRE
    {
        /// <summary>(Vector3 coords, int explosionType, float damageScale, bool isAudible, bool isInvisible, float cameraShake) : void. Name: corroborated.</summary>
        public const ulong ADD_EXPLOSION = 0x6256dacf8290a709;
        /// <summary>(Vector3 coords, int explosionType, uint (hash) explosionFx, float damageScale, bool isAudible, bool isInvisible, float cameraShake) : void. Name: corroborated.</summary>
        public const ulong ADD_EXPLOSION_WITH_USER_VFX = 0xc5985661ac45da60;
        /// <summary>(Ped ped, Vector3 coords, int explosionType, float damageScale, bool isAudible, bool isInvisible, float cameraShake) : void. Name: guide-order-conflict.</summary>
        public const ulong ADD_OWNED_EXPLOSION = 0x9b2b2fe927b56e85;
        /// <summary>(out Vector3 outPosition, Vector3 coords) : bool. Name: corroborated.</summary>
        public const ulong GET_CLOSEST_FIRE_POS = 0x80bb7d9e49b9049a;
        /// <summary>(Vector3 coords, float radius) : int. Name: corroborated.</summary>
        public const ulong GET_NUMBER_OF_FIRES_IN_RANGE = 0x0519e1f7069e8439;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTITY_ON_FIRE = 0x31da83c1e4283c8e;
        /// <summary>(int explosionType, Vector3 vec1, Vector3 vec2) : bool. Name: corroborated.</summary>
        public const ulong IS_EXPLOSION_ACTIVE_IN_AREA = 0x4005500f26917d51;
        /// <summary>(int explosionType, Vector3 vec1, Vector3 vec2) : bool. Name: corroborated.</summary>
        public const ulong IS_EXPLOSION_IN_AREA = 0xec5da52c7c6e45bc;
        /// <summary>(int explosionType, Vector3 coords, float radius) : bool. Name: corroborated.</summary>
        public const ulong IS_EXPLOSION_IN_SPHERE = 0x27d3446f29d227b9;
        /// <summary>(Entity entity, float intensity, int boneIndex, int fireFlags) : void. Name: corroborated.</summary>
        public const ulong START_ENTITY_FIRE = 0x5bb297dd3b238be7;
        /// <summary>(Vector3 coords, float p4, string soundsetName, float p7, int p8) : int. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong START_SCRIPT_FIRE = 0xfbafc777947c9e81;
        /// <summary>(Entity entity0, bool p0, bool p1) : void. Name: corroborated.</summary>
        public const ulong STOP_ENTITY_FIRE = 0x3bf3e1677c6f8ae2;
        /// <summary>(Vector3 coords, float radius) : void. Name: corroborated.</summary>
        public const ulong STOP_FIRE_IN_RANGE = 0x42bde8f724c70db8;
        /// <summary>(Entity entity) : bool. Name: guide.</summary>
        public const ulong _IS_ENTITY_BEING_DAMAGED_BY_FIRE = 0x2308366d5bbaba6d;
        /// <summary>(Entity entity) : bool. Name: guide.</summary>
        public const ulong _IS_ENTITY_CONSUMED_BY_FIRE = 0x3f29a69c323dacaa;
        /// <summary>(int explosionType, int volume) : bool. Name: guide.</summary>
        public const ulong _IS_EXPLOSION_IN_VOLUME = 0x3036ef851db7dd5b;
    }
    public static class FLOCK
    {
        /// <summary>(Ped animal, int index) : bool. Name: guide-order-conflict.</summary>
        public const ulong GET_ANIMAL_TUNING_BOOL_PARAM = 0xb5c699fce3e66c7d;
        /// <summary>(Ped animal, int index, bool value) : void. Name: guide-order-conflict.</summary>
        public const ulong SET_ANIMAL_TUNING_BOOL_PARAM = 0x05a68e78600e1fbd;
        /// <summary>(Ped animal, int index, float value) : void. Name: guide-order-conflict.</summary>
        public const ulong SET_ANIMAL_TUNING_FLOAT_PARAM = 0x8688dbb03425dd37;
        /// <summary>(Ped ped, int toggle) : void. Name: guide.</summary>
        public const ulong _SET_ANIMAL_IS_WILD = 0x320c3ff45146827b;
    }
    public static class GRAPHICS
    {
        /// <summary>(Vector3 coords, float p3) : void. Name: corroborated.</summary>
        public const ulong ADD_PETROL_TRAIL_DECAL_INFO = 0x2fc2d1758ccab049;
        /// <summary>(Vector3 coords, float radius, int modType, int flags, Entity entity4) : int. Name: corroborated.</summary>
        public const ulong ADD_VEG_MODIFIER_SPHERE = 0xa88ba18b05af086d;
        /// <summary>(uint (hash) effectNameHash) : bool. Name: guide-order-conflict.</summary>
        public const ulong ANIMPOSTFX_IS_PRELOADING_BY_STACKHASH = 0x64792738a6157ff8;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong ANIMPOSTFX_STOP_ALL = 0xb39b02de99a9f5f2;
        /// <summary>() : bool. Name: inferred-medium.</summary>
        public const ulong BEGIN_CREATE_MISSION_CREATOR_PHOTO_PREVIEW = 0x9a94e2d4e005df1f;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong BEGIN_TAKE_HIGH_QUALITY_PHOTO = 0x5fe4cb1e5ea4003f;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong CLEAR_TIMECYCLE_MODIFIER = 0x29cb6e04f1c0b50d;
        /// <summary>() : uint (hash). Name: corroborated.</summary>
        public const ulong CREATE_TRACKED_POINT = 0xa839634604bfa34c;
        /// <summary>(int point) : void. Name: corroborated.</summary>
        public const ulong DESTROY_TRACKED_POINT = 0xef6070e3c85a66dd;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong DISABLE_ENTITYMASK = 0x5c23c2f2a366875d;
        /// <summary>(int p0) : bool. Name: inferred-medium.</summary>
        public const ulong DOES_LATEST_BRIEF_STRING_EXIST = 0x9a14672a29c1b934;
        /// <summary>(int ptfxHandle) : bool. Name: corroborated.</summary>
        public const ulong DOES_PARTICLE_FX_LOOPED_EXIST = 0x9e1770d5622a500a;
        /// <summary>(int binkMovie, float p1, float p2, float p3, float p4, float p5, int r, int g, int b, int a) : void. Name: inferred-high.</summary>
        public const ulong DRAW_BINK_MOVIE = 0xc55c0c33d58cec75;
        /// <summary>(Vector3 pos, int colorR, int colorG, int colorB, float range, float intensity) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong DRAW_LIGHT_WITH_RANGE = 0xf206d80b2d261fb3;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong ENABLE_ENTITYMASK = 0x85ab03eb0552dc21;
        /// <summary>(bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong ENABLE_MOVIE_SUBTITLES = 0xcbf612621ad6d7e4;
        /// <summary>() : void. Name: inferred-medium.</summary>
        public const ulong ENABLE_PROCOBJ_CREATION = 0xe7a3904d7ed3ea9c;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong END_PETROL_TRAIL_DECALS = 0x6cc0c4a9f1ed9551;
        /// <summary>(int toggle) : void. Name: inferred-medium.</summary>
        public const ulong FORCE_EXPOSURE_READBACK = 0x03a0bbfa38903b3d;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong FREE_MEMORY_FOR_HIGH_QUALITY_PHOTO = 0xc690ffd52baab827;
        /// <summary>(out int x, out int y) : void. Name: inferred-medium.</summary>
        public const ulong GET_ACTUAL_SCREEN_RESOLUTION = 0xb7ae79eb148bba50;
        /// <summary>(Vector3 world, out float screenX, out float screenY) : bool. Name: corroborated.</summary>
        public const ulong GET_SCREEN_COORD_FROM_WORLD_COORD = 0x3374f13934af2850;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_STATUS_OF_SAVE_HIGH_QUALITY_PHOTO = 0x8bf6dc7c2999c13c;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_STATUS_OF_SORTED_LIST_OPERATION = 0x8bf742f34d776b32;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_STATUS_OF_TAKE_HIGH_QUALITY_PHOTO = 0xc334e8dab5c258b3;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_TIMECYCLE_MODIFIER_INDEX = 0x6c1d4c2c58fac6bd;
        /// <summary>() : float. Name: inferred-medium.</summary>
        public const ulong GET_TV_VOLUME = 0xcea3ca9cbc0e6009;
        /// <summary>() : bool. Name: inferred-medium.</summary>
        public const ulong GET_USINGNIGHTVISION = 0x52abe06d336ce110;
        /// <summary>() : bool. Name: inferred-medium.</summary>
        public const ulong GET_USINGSEETHROUGH = 0x0b15ca92a2856813;
        /// <summary>(int point) : bool. Name: corroborated.</summary>
        public const ulong IS_TRACKED_POINT_VISIBLE = 0xea604b72344fa945;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong QUEUE_OPERATION_TO_CREATE_SORTED_LIST_OF_PHOTOS = 0x778cb5815bd120e1;
        /// <summary>(int decal) : void. Name: corroborated.</summary>
        public const ulong REMOVE_DECAL = 0xd14f4477b658dfaa;
        /// <summary>(Object obj) : void. Name: corroborated.</summary>
        public const ulong REMOVE_DECALS_FROM_OBJECT = 0x1ffecebf04768d45;
        /// <summary>(Vehicle vehicle) : void. Name: inferred-medium.</summary>
        public const ulong REMOVE_DECALS_FROM_VEHICLE = 0x28d1ea2eead34512;
        /// <summary>(Vector3 coords, float range) : void. Name: corroborated.</summary>
        public const ulong REMOVE_DECALS_IN_RANGE = 0xfd6fd4bf7921a605;
        /// <summary>(int ptfxHandle, bool p1) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REMOVE_PARTICLE_FX = 0x863676d6ba6a670a;
        /// <summary>(Vector3 coords, float radius) : void. Name: corroborated.</summary>
        public const ulong REMOVE_PARTICLE_FX_IN_RANGE = 0x359dc497784a6fa1;
        /// <summary>(int vegModifierHandle, bool p1) : void. Name: corroborated.</summary>
        public const ulong REMOVE_VEG_MODIFIER_SPHERE = 0xfc04985d630e7c93;
        /// <summary>(Vehicle vehicle, int p1) : void. Name: inferred-medium.</summary>
        public const ulong REMOVE_VEHICLE_CREW_EMBLEM = 0x80843699c4b400f2;
        /// <summary>(string textureDict, bool p1) : void. Name: inferred-medium.</summary>
        public const ulong REQUEST_STREAMED_TEXTURE_DICT = 0x7564a64b94c1ff5e;
        /// <summary>(int name) : void. Name: corroborated.</summary>
        public const ulong RESET_PARTICLE_FX_OVERRIDE = 0x0818d210d8b4c254;
        /// <summary>(bool unused) : bool. Name: corroborated.</summary>
        public const ulong SAVE_HIGH_QUALITY_PHOTO = 0x8949756ea89c6027;
        /// <summary>(int ptfxHandle, float alpha) : void. Name: corroborated.</summary>
        public const ulong SET_PARTICLE_FX_LOOPED_ALPHA = 0xdcb08fab77879189;
        /// <summary>(int ptfxHandle, float r, float g, float b, bool p4) : void. Name: corroborated.</summary>
        public const ulong SET_PARTICLE_FX_LOOPED_COLOUR = 0x9e39ef33dc678603;
        /// <summary>(int ptfxHandle, int propertyName, float amount, bool noNetwork) : void. Name: guide-order-conflict.</summary>
        public const ulong SET_PARTICLE_FX_LOOPED_EVOLUTION = 0x4f05327fc98b0c76;
        /// <summary>(int ptfxHandle, float range) : void. Name: corroborated.</summary>
        public const ulong SET_PARTICLE_FX_LOOPED_FAR_CLIP_DIST = 0x25f5285564fb2b8e;
        /// <summary>(int ptfxHandle, Vector3 coords, Vector3 rot) : void. Name: corroborated.</summary>
        public const ulong SET_PARTICLE_FX_LOOPED_OFFSETS = 0x36b017c42c5b56a0;
        /// <summary>(int ptfxHandle, float scale) : void. Name: corroborated.</summary>
        public const ulong SET_PARTICLE_FX_LOOPED_SCALE = 0x672f6c48e561e3f2;
        /// <summary>(float alpha) : void. Name: corroborated.</summary>
        public const ulong SET_PARTICLE_FX_NON_LOOPED_ALPHA = 0x58fd9315175ca6c7;
        /// <summary>(float r, float g, float b) : void. Name: corroborated.</summary>
        public const ulong SET_PARTICLE_FX_NON_LOOPED_COLOUR = 0x9a885ca49f47a412;
        /// <summary>(int oldAsset, int newAsset) : void. Name: corroborated.</summary>
        public const ulong SET_PARTICLE_FX_OVERRIDE = 0x6163816a418ee5e9;
        /// <summary>(int drawOrder) : void. Name: corroborated.</summary>
        public const ulong SET_SCRIPT_GFX_DRAW_ORDER = 0xe374c7eb303387c6;
        /// <summary>(float scale) : void. Name: inferred-medium.</summary>
        public const ulong SET_SKIDMARK_RANGE_SCALE = 0xf0738b2f5ac37282;
        /// <summary>(float strength) : void. Name: corroborated.</summary>
        public const ulong SET_TIMECYCLE_MODIFIER_STRENGTH = 0x3ab3c0c80248b363;
        /// <summary>(int point, Vector3 coords, float radius) : void. Name: corroborated.</summary>
        public const ulong SET_TRACKED_POINT_INFO = 0xbfb2b0d309025c2b;
        /// <summary>(float strength) : void. Name: corroborated.</summary>
        public const ulong SET_TRANSITION_OUT_OF_TIMECYCLE_MODIFIER = 0xdf26aa2b44938f80;
        /// <summary>(int modifierName, float transition) : void. Name: corroborated.</summary>
        public const ulong SET_TRANSITION_TIMECYCLE_MODIFIER = 0x0b7e27f3006d85f6;
        /// <summary>(int p0, float p1) : void. Name: corroborated.</summary>
        public const ulong START_PETROL_TRAIL_DECALS = 0xafb0ffceb90db929;
        /// <summary>(int ptfxHandle, bool p1) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong STOP_PARTICLE_FX_LOOPED = 0xf774ecc4dd68f0c5;
        /// <summary>() : void. Name: inferred-medium.</summary>
        public const ulong UI3DSCENE_CLEAR_PATCHED_DATA = 0x7fd1cceae434bf6d;
        /// <summary>(int name) : void. Name: corroborated.</summary>
        public const ulong USE_PARTICLE_FX_ASSET = 0x3dcb22ed5ef24f80;
        /// <summary>(Vehicle vehicle, float p1) : void. Name: inferred-medium.</summary>
        public const ulong WASH_DECALS_FROM_VEHICLE = 0x4dba312a4981ea48;
        /// <summary>(Vector3 coords, float range, float p4) : void. Name: inferred-medium.</summary>
        public const ulong WASH_DECALS_IN_RANGE = 0xa46ca2766b1a6b7d;
        /// <summary>(Vector3 coords, bool unused) : void. Name: guide.</summary>
        public const ulong _ADD_BLOOD_POOL = 0x59feb2b005d13387;
        /// <summary>(Ped ped) : void. Name: guide.</summary>
        public const ulong _ADD_BLOOD_POOLS_FOR_PED = 0x0c1416c020317316;
        /// <summary>(Ped ped, float p1, float size, float p3, int i4) : void. Name: guide.</summary>
        public const ulong _ADD_BLOOD_POOLS_FOR_PED_WITH_PARAMS = 0x9105b6b43cb611e1;
        /// <summary>(Vector3 coords, float p3, float size, float p5, bool permanent, float p7, bool p8) : void. Name: guide.</summary>
        public const ulong _ADD_BLOOD_POOL_2 = 0x8a54239508f7d679;
        /// <summary>(Entity entity, int mask) : void. Name: guide.</summary>
        public const ulong _ADD_ENTITY_TO_ENTITY_MASK = 0xeacafcdc3907e032;
        /// <summary>(Entity entity, int mask, float intensity) : void. Name: guide.</summary>
        public const ulong _ADD_ENTITY_TO_ENTITY_MASK_WITH_INTENSITY = 0xcac3f6ca6a721426;
        /// <summary>(int volume, int p1, int flags, Entity entity3) : int. Name: guide.</summary>
        public const ulong _ADD_VEG_MODIFIER_ZONE = 0xe17466cc42ccdbd7;
        /// <summary>(int effectName) : uint (hash). Name: guide.</summary>
        public const ulong _ANIMPOSTFX_GET_STACKHASH = 0x6e0032647bd3336b;
        /// <summary>(uint (hash) effectNameHash) : bool. Name: guide.</summary>
        public const ulong _ANIMPOSTFX_IS_STACKHASH_PLAYING = 0x651f95d81107c58a;
        /// <summary>(uint (hash) effectNameHash) : void. Name: guide.</summary>
        public const ulong _ANIMPOSTFX_PLAY_TAG = 0x4750a74c6472a2b3;
        /// <summary>(uint (hash) effectNameHash) : void. Name: guide.</summary>
        public const ulong _ANIMPOSTFX_PRELOAD_POSTFX_BY_STACKHASH = 0xd4042b270c1fc6cd;
        /// <summary>(int effectName, int p1, float potency) : void. Name: guide.</summary>
        public const ulong _ANIMPOSTFX_SET_POTENCY = 0xe923ad9f068d0f54;
        /// <summary>(int effectName, float strength) : void. Name: guide.</summary>
        public const ulong _ANIMPOSTFX_SET_STRENGTH = 0xa4d48db9354b22d2;
        /// <summary>(uint (hash) effectNameHash) : void. Name: guide.</summary>
        public const ulong _ANIMPOSTFX_STOP_STACKHASH_POSTFX = 0x0a91ec79125a3413;
        /// <summary>(int effectName) : void. Name: guide.</summary>
        public const ulong _ANIMPOSTFX_STOP_TAG = 0xabe54678528b3dd5;
        /// <summary>(Object pickupObject, bool toggle) : void. Name: guide.</summary>
        public const ulong _BLOCK_PICKUP_OBJECT_LIGHT = 0xee61e22eaf3ebcd7;
        /// <summary>(bool disable) : void. Name: guide.</summary>
        public const ulong _DISABLE_FAR_ARTIFICIAL_LIGHTS = 0x953d811632d7b1d0;
        /// <summary>() : float. Name: verified-medium.</summary>
        public const ulong _GET_ASPECT_RATIO = 0xf9f0fe6c20641ba6;
        /// <summary>() : int. Name: guide.</summary>
        public const ulong _GET_CURRENT_NUMBER_OF_LOCAL_PHOTOS = 0x84e2fff3873a9475;
        /// <summary>(struct ref0, uint (hash) dict) : bool. Name: guide.</summary>
        public const ulong _IS_TEXTURE_IN_DICT = 0x42128cc45d5ae796;
        /// <summary>(int iTrackedPoint) : int. Name: guide.</summary>
        public const ulong _NUM_PIXELS_VISIBLE_AT_TRACKED_POINT = 0x25901836201ccd5a;
        /// <summary>(Entity entity) : void. Name: guide.</summary>
        public const ulong _REMOVE_ENTITY_FROM_ENTITY_MASK = 0x800acb87a9587917;
        /// <summary>(Entity entity, int red, int green, int blue) : void. Name: guide.</summary>
        public const ulong _SET_LIGHTS_COLOR_FOR_ENTITY = 0x9dd690b6913d5986;
        /// <summary>(Entity entity, float intensity) : void. Name: guide.</summary>
        public const ulong _SET_LIGHTS_INTENSITY_FOR_ENTITY = 0x53a80d1bf83f0785;
    }
    public static class HUD
    {
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong BUSYSPINNER_IS_ON = 0x209ec5de7dc4084e;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong BUSYSPINNER_OFF = 0xf157b2f9a70bbe46;
        /// <summary>(int blip) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong DOES_BLIP_EXIST = 0xbf7f4c4e327d05e8;
        /// <summary>(int blip) : Vector3. Name: corroborated.</summary>
        public const ulong GET_BLIP_COORDS = 0x684259fcdfe3ce68;
        /// <summary>(Entity entity, uint (hash) hash1) : int. Name: corroborated.</summary>
        public const ulong GET_BLIP_FROM_ENTITY = 0x4292902f92d3be57;
        /// <summary>(Vector3 world, out Vector3 screenX, out Vector3 screenY) : int. Name: corroborated.</summary>
        public const ulong GET_HUD_SCREEN_POSITION_FROM_WORLD_POSITION = 0x710ef4bd4c637e9d;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_WAYPOINT_ACTIVE = 0x3954a11bdfd4e440;
        /// <summary>() : void. Name: inferred-medium.</summary>
        public const ulong OPEN_REPORTUGC_MENU = 0x450048896acc781d;
        /// <summary>(struct blip) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REMOVE_BLIP = 0xb8555ab50d3c3625;
        /// <summary>(int blip, Vector3 pos) : bool. Name: corroborated.</summary>
        public const ulong SET_BLIP_COORDS = 0x1dc2b631b0098b0a;
        /// <summary>(int blip, int i1) : void. Name: corroborated.</summary>
        public const ulong SET_BLIP_NAME_TO_PLAYER_NAME = 0xe43d4ba6f6c22a5c;
        /// <summary>(int blip, float scale) : bool. Name: corroborated.</summary>
        public const ulong SET_BLIP_SCALE = 0x84d05da82c78bbe9;
        /// <summary>(int blip, uint (hash) hash, bool p2) : void. Name: corroborated.</summary>
        public const ulong SET_BLIP_SPRITE = 0xf812ada38b08b2cd;
        /// <summary>(Vector3 coords, uint (hash) p3) : void. Name: corroborated.</summary>
        public const ulong SET_MINIMAP_FOW_REVEAL_COORDINATE = 0xa99134918ccb7bfd;
        /// <summary>(int renderId) : void. Name: corroborated.</summary>
        public const ulong SET_TEXT_RENDER_ID = 0xd72a98a81aaf321e;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong SET_WAYPOINT_OFF = 0xfdf2cbc60573be17;
        /// <summary>(uint (hash) typeHash, float x, float y, float z) : void. Name: corroborated.</summary>
        public const ulong TRIGGER_SONAR_BLIP = 0xc3203f118d22bcd0;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong UNLOCK_MINIMAP_ANGLE = 0xe8643d5fac8c2171;
        /// <summary>(string text) : void. Name: guide.</summary>
        public const ulong _BUSYSPINNER_SET_TEXT = 0x33bac61b8087328a;
        /// <summary>(uint (hash) colorNameHash, out int red, out int green, out int blue, out int alpha) : void. Name: guide.</summary>
        public const ulong _GET_COLOR_FROM_NAME = 0x05064e36467e22d2;
        /// <summary>(int id) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_CLEAR_HORIZONTAL_ORIENTATION = 0xbebd6cd59f6aca73;
        /// <summary>(int prompt, Vector3 coords) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_CONTEXT_SET_POINT = 0xd3c7b04c517b3a11;
        /// <summary>(int prompt, float radius) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_CONTEXT_SET_RADIUS = 0x48835b97f38e7ffe;
        /// <summary>(int prompt, Entity volume) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_CONTEXT_SET_VOLUME = 0x998bdc41b2ef8bf9;
        /// <summary>(int prompt) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_DELETE = 0xb2ec30a6ff121772;
        /// <summary>(int prompt) : bool. Name: guide.</summary>
        public const ulong _UI_PROMPT_HAS_HOLD_MODE_COMPLETED = 0xbf10f9e81f09a0f9;
        /// <summary>(int prompt) : bool. Name: guide.</summary>
        public const ulong _UI_PROMPT_IS_ENABLED = 0x4a7480d7f2ff1220;
        /// <summary>(int prompt) : bool. Name: guide.</summary>
        public const ulong _UI_PROMPT_IS_JUST_PRESSED = 0xe2c0533ad878339e;
        /// <summary>(int prompt) : bool. Name: guide.</summary>
        public const ulong _UI_PROMPT_IS_PRESSED = 0xff799680de19f1dc;
        /// <summary>(int prompt) : bool. Name: guide.</summary>
        public const ulong _UI_PROMPT_IS_VALID = 0x22ea7656cb8b9604;
        /// <summary>() : int. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _UI_PROMPT_REGISTER_BEGIN = 0xa5ae6be6fb06821b;
        /// <summary>(int prompt) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_REGISTER_END = 0x5dd527460855d969;
        /// <summary>(int prompt, uint (hash) action) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_ALLOWED_ACTION = 0x7c34f150a9a3e31e;
        /// <summary>(int prompt, int attribute, bool enabled) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_ATTRIBUTE = 0x1d1e7fc0a9f1892a;
        /// <summary>(int prompt, uint (hash) action) : int. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_CONTROL_ACTION = 0x6b5f7da74acad48b;
        /// <summary>(int prompt, bool toggle) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_ENABLED = 0xc59cf2de75f04b2f;
        /// <summary>(int prompt, int autoFillTimeMs, int holdTimeMs) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_HOLD_AUTO_FILL_MODE = 0xc83eba29c316cd18;
        /// <summary>(int prompt) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_HOLD_INDEFINITELY_MODE = 0x14d07d2e15a330b1;
        /// <summary>(int prompt, int autoFillTimeMs, int mashes) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_MASH_AUTO_FILL_MODE = 0x833997fe93c6a782;
        /// <summary>(int prompt) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_MASH_INDEFINITELY_MODE = 0xed8d8d8b8499176c;
        /// <summary>(int prompt, float p1, float p2, float p3, float p4) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_MASH_MANUAL_MODE = 0x742c3e39cd208d62;
        /// <summary>(int prompt, float speed) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_MASH_MANUAL_MODE_DECAY_SPEED = 0x80464bce82c6c3db;
        /// <summary>(int prompt, float rate) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_MASH_MANUAL_MODE_INCREASE_PER_PRESS = 0x9fc957aa5f2e2863;
        /// <summary>(int prompt, float speed) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_MASH_MANUAL_MODE_PRESSED_GROWTH_SPEED = 0x67a7d3d6a9244d90;
        /// <summary>(int prompt, int mashes) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_MASH_MODE = 0xf8e3808e209bdc40;
        /// <summary>(int prompt, int mashes, float p2, float p3) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_MASH_WITH_RESISTANCE_MODE = 0xa105860a32e4200e;
        /// <summary>(int prompt, int depletionTimeMs) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_PRESSED_TIMED_MODE = 0xae2abd89eb8c2c50;
        /// <summary>(int prompt, int priority) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_PRIORITY = 0x2f2e9d7635db0ad7;
        /// <summary>() : uint (hash). Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_REGISTER_HORIZONTAL_ORIENTATION = 0x14dd376a26ba6ea8;
        /// <summary>(int prompt, float p1, int counterclockwise) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_ROTATE_MODE = 0x04c2da7e85418f6a;
        /// <summary>(int prompt, int releaseMode) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_STANDARD_MODE = 0x66888be43399a986;
        /// <summary>(int prompt, int mode) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_TRANSPORT_MODE = 0x38c599aa7891b5ca;
        /// <summary>(int prompt, int type) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_TYPE = 0x6406dc4e0b5a3baf;
        /// <summary>(int prompt, bool toggle) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_URGENT_PULSING_ENABLED = 0xf70580d33a0bd711;
        /// <summary>(int prompt, bool toggle) : void. Name: guide.</summary>
        public const ulong _UI_PROMPT_SET_VISIBLE = 0x021f8a118edea533;
    }
    public static class IK
    {
        /// <summary>(Ped ped, int ikIndex) : bool. Name: guide.</summary>
        public const ulong _INVERSE_KINEMATICS_IS_ACTIVE = 0xaf2338ba9f67ec6e;
        /// <summary>(Ped ped, struct args) : void. Name: guide.</summary>
        public const ulong _INVERSE_KINEMATICS_POINT_AT = 0x13afbb72f46085fe;
        /// <summary>(Ped ped, struct args) : void. Name: guide.</summary>
        public const ulong _INVERSE_KINEMATICS_REQUEST_LOOK_AT = 0xcbd44b3a990614bb;
        /// <summary>(Ped ped, int ikIndex, bool disabled) : void. Name: guide.</summary>
        public const ulong _INVERSE_KINEMATICS_SET_DISABLED_FOR_PED = 0x0449c28df1540e7d;
    }
    public static class INTERIOR
    {
        /// <summary>(int interior, int entitySetName, int p2, bool b3) : void. Name: corroborated.</summary>
        public const ulong ACTIVATE_INTERIOR_ENTITY_SET = 0xee3128c6e8b2f554;
        /// <summary>(Entity entity) : void. Name: corroborated.</summary>
        public const ulong CLEAR_ROOM_FOR_ENTITY = 0x4035ec575e89d2a4;
        /// <summary>(int interior, int entitySetName, bool p2) : void. Name: corroborated.</summary>
        public const ulong DEACTIVATE_INTERIOR_ENTITY_SET = 0xf85ae000cc47e5d3;
        /// <summary>(Entity entity, int interior, uint (hash) roomHashKey) : void. Name: corroborated.</summary>
        public const ulong FORCE_ROOM_FOR_ENTITY = 0xb36896ba43d65676;
        /// <summary>(Vector3 coords) : int. Name: corroborated.</summary>
        public const ulong GET_INTERIOR_AT_COORDS = 0xa3b96f8f322c9361;
        /// <summary>(Vector3 coords, string interiorType) : int. Name: corroborated.</summary>
        public const ulong GET_INTERIOR_AT_COORDS_WITH_TYPE = 0x5cc4ec3f5529e8f5;
        /// <summary>(Vector3 coords) : int. Name: corroborated.</summary>
        public const ulong GET_INTERIOR_FROM_COLLISION = 0xde705969afab2e5a;
        /// <summary>(Entity entity) : int. Name: corroborated.</summary>
        public const ulong GET_INTERIOR_FROM_ENTITY = 0xa89b909e4be89767;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_INTERIOR_FROM_PRIMARY_VIEW = 0x0eda39aa4375d7e0;
        /// <summary>(int interior, out Vector3 position, out hash nameHash) : void. Name: corroborated.</summary>
        public const ulong GET_INTERIOR_LOCATION_AND_NAMEHASH = 0xc3d4fd797bae1782;
        /// <summary>(Entity entity) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_KEY_FOR_ENTITY_IN_ROOM = 0x61e0b9fcd8284908;
        /// <summary>(Entity entity) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_ROOM_KEY_FROM_ENTITY = 0x14ad5039f891b91f;
        /// <summary>(Vector3 coords) : bool. Name: corroborated.</summary>
        public const ulong IS_COLLISION_MARKED_OUTSIDE = 0xae81da4d0d6ec694;
        /// <summary>(int interior, int entitySetName) : bool. Name: corroborated.</summary>
        public const ulong IS_INTERIOR_ENTITY_SET_ACTIVE = 0xeda0a7bdcd7ef35d;
        /// <summary>(int interior) : bool. Name: corroborated.</summary>
        public const ulong IS_INTERIOR_READY = 0x2ba240376bea9f2d;
        /// <summary>(Ped ped0) : bool. Name: inferred-medium.</summary>
        public const ulong IS_INTERIOR_SCENE = 0xaf04efe13f20e9e6;
        /// <summary>(int interior) : bool. Name: corroborated.</summary>
        public const ulong IS_VALID_INTERIOR = 0xa6086093fe83e4ce;
        /// <summary>(int interior) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong PIN_INTERIOR_IN_MEMORY = 0x4097fe9742c2cc15;
        /// <summary>(Entity entity, int interior) : void. Name: corroborated.</summary>
        public const ulong RETAIN_ENTITY_IN_INTERIOR = 0xa0e940a3a429e98c;
        /// <summary>(int interior) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong UNPIN_INTERIOR = 0x7eb09faaf802e5f4;
        /// <summary>(int interior, int entitySetName) : bool. Name: guide.</summary>
        public const ulong _IS_INTERIOR_ENTITY_SET_VALID = 0x8ef037d92a900e8f;
    }
    public static class INVENTORY
    {
        /// <summary>(int inventoryId, struct guid, uint (hash) slotId) : int. Name: corroborated.</summary>
        public const ulong INVENTORY_GET_CHILDREN_IN_SLOT_COUNT = 0x60c53abafcc11b47;
        /// <summary>(int inventoryId, struct guid, uint (hash) p2, uint (hash) slotId, struct outGuid) : bool. Name: corroborated.</summary>
        public const ulong INVENTORY_GET_GUID_FROM_ITEMID = 0xe7a37576779202c1;
        /// <summary>(int inventoryId, struct inData, struct outData, bool p3) : bool. Name: corroborated.</summary>
        public const ulong INVENTORY_GET_INVENTORY_ITEM = 0x3b546f7668ff1710;
        /// <summary>(int i0, uint (hash) item, uint (hash) p1) : uint (hash). Name: guide.</summary>
        public const ulong _GET_DEFAULT_ITEM_SLOT_INFO = 0xa827e8bd9bad4e2c;
        /// <summary>(int i0, int inventoryId, uint (hash) eRoleMaxLevel) : int. Name: guide.</summary>
        public const ulong _GET_ITEM_ROLE_MAX_LEVEL_COUNT = 0xf130826a5222e183;
        /// <summary>(int i0, uint (hash) provision, uint (hash) slotId) : int. Name: guide.</summary>
        public const ulong _GET_ITEM_SLOT_MAX_COUNT = 0x1d895ab517f1af41;
        /// <summary>(int inventoryId, struct filter, out int numInCollection) : int. Name: guide.</summary>
        public const ulong _INVENTORY_CREATE_ITEM_COLLECTION_WITH_FILTER = 0xc1a5c0029bf076f3;
        /// <summary>(int inventoryId, struct guid, bool bEquipped, uint (hash) hash3) : int. Name: guide.</summary>
        public const ulong _INVENTORY_EQUIP_ITEM_WITH_GUID = 0x7ad89f2f8cbcee1d;
        /// <summary>(int p3, int p4) : long. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _INVENTORY_GET_FULL_INVENTORY_ITEM_DATA = 0x4fc0409efda5e4e0;
        /// <summary>(Ped ped) : int. Name: guide.</summary>
        public const ulong _INVENTORY_GET_INVENTORY_ID_FROM_PED = 0x5c09919cec2dcb5d;
        /// <summary>(int inventoryId, struct parentGuid, int childIndex, struct outInventoryItem) : bool. Name: guide.</summary>
        public const ulong _INVENTORY_GET_INVENTORY_ITEM_CHILD = 0xd4c7c4bb3265b7a0;
        /// <summary>(uint (hash) item, out int outSlotIds, int maxResults) : bool. Name: guide.</summary>
        public const ulong _INVENTORY_GET_INVENTORY_ITEM_COMPATIBLE_SLOTS = 0x6f84bbd7653ac349;
        /// <summary>(int inventoryId, struct guid, bool p2) : int. Name: guide.</summary>
        public const ulong _INVENTORY_GET_INVENTORY_ITEM_COUNT_WITH_GUID = 0xfdc7ddee3681f2dc;
        /// <summary>(int inventoryId, uint (hash) eInventoryItem, bool p2) : int. Name: guide.</summary>
        public const ulong _INVENTORY_GET_INVENTORY_ITEM_COUNT_WITH_ITEMID = 0x0368842118780fa2;
        /// <summary>(int inventoryId, struct guid, uint (hash) slotId, int p3, struct p4) : bool. Name: guide.</summary>
        public const ulong _INVENTORY_GET_INVENTORY_ITEM_EQUIPPED_IN_SLOT = 0x4da0a53541feda8e;
        /// <summary>(uint (hash) p0, struct p1, int p2) : bool. Name: guide.</summary>
        public const ulong _INVENTORY_GET_INVENTORY_ITEM_FIT_SLOT = 0x90507b02466e01e9;
        /// <summary>(int collectionId, int itemIndex, struct itemData) : bool. Name: guide.</summary>
        public const ulong _INVENTORY_GET_ITEM_FROM_COLLECTION_INDEX = 0x2c0326487d05db3c;
        /// <summary>(int collectionId) : bool. Name: guide.</summary>
        public const ulong _INVENTORY_RELEASE_ITEM_COLLECTION = 0xe6bd179abd5d0cc5;
        /// <summary>(int inventoryId, struct guid2) : int. Name: guide.</summary>
        public const ulong _INVENTORY_SWAP_INVENTORY_ITEM = 0xe4325ceb0d8ac296;
        /// <summary>(bool enable, struct ref1, bool mirrorTransactions) : bool. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _INVENTORY_USE_MISSION_INVENTORY = 0x439300a7595560a9;
        /// <summary>(Entity entity0, struct p0) : void. Name: guide.</summary>
        public const ulong _SET_ITEM_PROMPT_INFO_REQUEST = 0xcaf09bec02be2e2b;
    }
    public static class ITEMDATABASE
    {
        /// <summary>(uint (hash) key, struct outData, int i2) : bool. Name: guide-order-conflict. Needs a script thread: refused.</summary>
        public const ulong ITEMDATABASE_FILLOUT_ITEM_BY_NAME = 0x82cbe33bd59ef411;
        /// <summary>(uint (hash) key, struct outData, int i2) : bool. Name: corroborated.</summary>
        public const ulong ITEMDATABASE_FILLOUT_ITEM_EFFECT_ID_INFO = 0xd802e54030d2c9f2;
        /// <summary>(uint (hash) key, struct outData, int i2) : bool. Name: corroborated.</summary>
        public const ulong ITEMDATABASE_FILLOUT_ITEM_INFO = 0x4023ec4d016f5443;
        /// <summary>(int i0, uint (hash) award) : bool. Name: corroborated.</summary>
        public const ulong ITEMDATABASE_IS_BUYABLE_AWARD_VALID = 0xc05bddebb318acdf;
        /// <summary>(int i0, uint (hash) key, uint (hash) category, uint (hash) slotId) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_CAN_EQUIP_ITEM_ON_CATEGORY = 0xa88bd51a7a9006d3;
        /// <summary>(long any0, long any1, struct data, long any3, long any4, long any5, long any6, int i7, out int size, int i9, int comparisonType) : int. Name: guide.</summary>
        public const ulong _ITEMDATABASE_CREATE_ITEM_COLLECTION = 0x65186bf78e105866;
        /// <summary>(uint (hash) item, uint (hash) tag, uint (hash) tagType) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_DOES_ITEM_HAVE_TAG = 0xa52a97a900a04a9f;
        /// <summary>(uint (hash) award, int index, out hash outData, int i3) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_FILLOUT_AWARD_ITEM_INFO = 0x229bb694ede2dffa;
        /// <summary>(uint (hash) award, int index, struct outData, int i3) : bool. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _ITEMDATABASE_FILLOUT_AWARD_UNLOCK_FLAG = 0x35d6bf6472fd66b7;
        /// <summary>(uint (hash) bundle, struct outData, int i2) : int. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _ITEMDATABASE_FILLOUT_BUNDLE_UI_DATA = 0xc8d72d9c8b3c4ef6;
        /// <summary>(uint (hash) award, out int outUnk, int p3) : bool. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _ITEMDATABASE_FILLOUT_BUY_AWARD_ACQUIRE_COSTS = 0x8985f65d4ad1df09;
        /// <summary>(uint (hash) award, struct outData, int i2) : bool. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _ITEMDATABASE_FILLOUT_BUY_AWARD_UI_DATA = 0x319e2840072f6107;
        /// <summary>(uint (hash) key, struct outData, int i2) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_FILLOUT_ITEM_EFFECT_IDS = 0x23aa44196c86419f;
        /// <summary>(uint (hash) key, struct outData, int i2) : int. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _ITEMDATABASE_FILLOUT_UI_DATA = 0x2398539f4790833d;
        /// <summary>(uint (hash) key, int index, struct outData, int i3, int i4) : bool. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _ITEMDATABASE_GET_ACQUIRE_COST = 0x985da88a988d57c3;
        /// <summary>(int i0, uint (hash) key) : uint (hash). Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_ACQUIRE_COSTS_COUNT = 0x6d2fbebbfe02252c;
        /// <summary>(uint (hash) award, struct outData, int i2) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_AWARD_COST_MODIFIERS = 0x5c7b18aa17e2fc87;
        /// <summary>(int i0, uint (hash) award) : uint (hash). Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_AWARD_ITEM_COUNT = 0x86a6e89ec0556d75;
        /// <summary>(int i0, uint (hash) award) : uint (hash). Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_AWARD_UNLOCK_FLAG_COUNT = 0x386c7dc8b7dd631f;
        /// <summary>(uint (hash) bundle, int index, struct outData, int i3) : bool. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _ITEMDATABASE_GET_BUNDLE_ACQUIRE_COST = 0x40078091c5f49985;
        /// <summary>(int i0, uint (hash) bundle) : uint (hash). Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_BUNDLE_ACQUIRE_COSTS_COUNT = 0x96d4162485ca58d5;
        /// <summary>(int i0, uint (hash) bundle) : int. Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_BUNDLE_ID = 0xf494897576e5ba69;
        /// <summary>(int bundleId, struct data, int i2) : int. Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_BUNDLE_ITEM_COUNT = 0xfefea206cccd96a4;
        /// <summary>(int bundleId, struct data, int index, int i3) : bool. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _ITEMDATABASE_GET_BUNDLE_ITEM_INFO = 0xb49974a8a2b75881;
        /// <summary>(int collectionId, int index, out hash outKey) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_COMPONENT_ITEM = 0x8df3d1be78af0965;
        /// <summary>(int i0, uint (hash) category) : uint (hash). Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_FITS_SLOT_COUNT = 0x403064b9d68f2e29;
        /// <summary>(uint (hash) category, int index, out hash outSlotId, int i3) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_FITS_SLOT_INFO = 0x9312ad9e88def3eb;
        /// <summary>(int i0, uint (hash) category) : uint (hash). Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_HAS_SLOT_COUNT = 0xa86288efbb6eaf97;
        /// <summary>(uint (hash) category, int index, out hash outSlotId, int i3) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_HAS_SLOT_INFO = 0x817c893075642f24;
        /// <summary>(int i0, uint (hash) key, uint (hash) defaultPathset) : int. Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_ITEM_PATHSET = 0xcee738c70bbad317;
        /// <summary>(uint (hash) key, struct outData, int i2) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_ITEM_PRICE_MODIFIERS = 0x8654f3b7b14c8554;
        /// <summary>(int i0, uint (hash) award) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_GET_PRIORITY_ACCESS_AWARD = 0xb3f7481910dab0e5;
        /// <summary>(uint (hash) bundle, int mode) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_IS_BUNDLE_VALID = 0x916359d1bcf77ed5;
        /// <summary>(int i0, uint (hash) key) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_IS_INTRINSIC_ITEM = 0x5f9c66a1cc80771c;
        /// <summary>(uint (hash) key, int mode) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_IS_KEY_VALID = 0x77ccc02e92a2ae4e;
        /// <summary>(int i0, int p0) : uint (hash). Name: guide.</summary>
        public const ulong _ITEMDATABASE_LOCALIZATION_GET_NUM_LABEL_TYPES = 0x76efb79531395be1;
        /// <summary>(int i0, int p0, int p1) : uint (hash). Name: guide.</summary>
        public const ulong _ITEMDATABASE_LOCALIZATION_GET_NUM_VALUES = 0x5ec11515b677a27d;
        /// <summary>(int i0, int p0, int p1) : int. Name: guide.</summary>
        public const ulong _ITEMDATABASE_LOCALIZATION_GET_TYPE = 0x2ff8c2b53540a2be;
        /// <summary>(int i0, int p0, uint (hash) label, int p2) : int. Name: guide.</summary>
        public const ulong _ITEMDATABASE_LOCALIZATION_GET_VALUE = 0x23129158651a9ef0;
        /// <summary>(int collectionId) : bool. Name: guide.</summary>
        public const ulong _ITEMDATABASE_RELEASE_ITEM_COLLECTION = 0x056cc52134484912;
    }
    public static class ITEMSET
    {
        /// <summary>(bool p0) : int. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong CREATE_ITEMSET = 0xccdff9a55e50e9f7;
        /// <summary>(int itemset) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong DESTROY_ITEMSET = 0xefab646d8ed43960;
        /// <summary>(int index, int itemset) : int. Name: corroborated.</summary>
        public const ulong GET_INDEXED_ITEM_IN_ITEMSET = 0xf05489edd8a5d1d3;
        /// <summary>(int itemset) : int. Name: corroborated.</summary>
        public const ulong GET_ITEMSET_SIZE = 0x539fe756aa0d1c8a;
        /// <summary>(int itemset) : bool. Name: corroborated.</summary>
        public const ulong IS_ITEMSET_VALID = 0xac10a3892cf89a2e;
        /// <summary>(int item, int itemset) : void. Name: corroborated.</summary>
        public const ulong REMOVE_FROM_ITEMSET = 0x4bd623db3a455bcd;
        /// <summary>(int itemset) : void. Name: guide.</summary>
        public const ulong _CLEAR_ITEMSET = 0xf6411eb9df5b40f1;
    }
    public static class LAW
    {
        /// <summary>(Ped player) : bool. Name: corroborated.</summary>
        public const ulong ARE_WITNESSES_ACTIVE = 0xd7790b74961e7e88;
        /// <summary>(Ped player) : int. Name: corroborated.</summary>
        public const ulong GET_WANTED_SCORE = 0xb7e09b7422a029fe;
        /// <summary>(Ped player, int i1, bool b2) : bool. Name: guide-order-conflict.</summary>
        public const ulong IS_LAW_INCIDENT_ACTIVE = 0xea75345552bfe39c;
        /// <summary>(Ped player, uint (hash) crimeType) : int. Name: corroborated.</summary>
        public const ulong NUM_CRIMES_SUPPRESSED = 0x6e0b837f3f717fb3;
        /// <summary>(Ped ped0, bool b1) : void. Name: guide.</summary>
        public const ulong _ARE_ANY_LAW_PEDS_INVESTIGATING = 0xd8fbd72a131c3cb4;
        /// <summary>(Ped ped0) : bool. Name: guide.</summary>
        public const ulong _ARE_LAW_PEDS_ENABLED_FOR_TRAIN = 0x9ca6b8e35dd3b90e;
        /// <summary>(int guardZoneName, Vector3 coords) : bool. Name: guide.</summary>
        public const ulong _CREATE_GUARD_ZONE_FOR_ENTITY = 0x9db8a12cf2b48817;
        /// <summary>(Ped ped0, Vector3 coords, int i2, int i3, uint (hash) dispatchResponseHash, int i5, bool b6) : int. Name: guide.</summary>
        public const ulong _CREATE_LAW_DISPATCH_RESPONSE_FOR_COORDS = 0x5b81b0768a340df4;
        /// <summary>(Ped ped0, bool toggle) : void. Name: guide.</summary>
        public const ulong _ENABLE_DISPATCH_LAW_2 = 0xb59b3dec8efbb72b;
        /// <summary>(Entity entity0, int i1, uint (hash) hash2) : int. Name: guide.</summary>
        public const ulong _FORCE_LAW_ON_LOCAL_PLAYER_IMMEDIATELY = 0x3c94a39b6a9aef07;
        /// <summary>(Ped player, int i1, bool b2) : uint (hash). Name: guide.</summary>
        public const ulong _GET_CRIME_DISPATCH_TYPE_FOR_PLAYER = 0xebe3619beb718537;
        /// <summary>(Ped player, int i1, bool b2) : float. Name: guide.</summary>
        public const ulong _GET_TIME_SINCE_LAST_SEEN_BY_LAW = 0xe206f7aa8e825dd7;
        /// <summary>(Ped player, int i1, bool b2) : bool. Name: guide.</summary>
        public const ulong _HAS_PLAYER_BEEN_FOUND_BY_LAW_ACTIVE_SEARCH = 0xad75fd1766ba5c1d;
        /// <summary>(Ped ped, bool b1) : bool. Name: guide.</summary>
        public const ulong _IS_GUARD_PED_INVESTIGATING = 0xc0b8505228bc3bd6;
        /// <summary>(Ped ped0, uint (hash) dispatchResponseHash, int i2) : void. Name: guide.</summary>
        public const ulong _SET_CUSTOM_LAW_DISPATCH_RESPONSE = 0x668d3d67ff63065d;
        /// <summary>(Ped ped, int behaviour) : void. Name: guide.</summary>
        public const ulong _SET_PED_LAW_BEHAVIOUR = 0x0e8bd0b87e6522a1;
    }
    public static class LOCALIZATION
    {
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_CURRENT_LANGUAGE = 0x397ca033246e825a;
    }
    public static class MAP
    {
        /// <summary>(uint (hash) blipHash, Vector3 coords) : int. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong BLIP_ADD_FOR_COORDS = 0x09692ffdaab262ac;
        /// <summary>(uint (hash) blipHash, Entity entity, uint (hash) hash2, int i3, Vector3 vec4, bool b5) : int. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong BLIP_ADD_FOR_ENTITY = 0x2591839edc08b3d0;
        /// <summary>(uint (hash) blipHash, Vector3 coords, float radius, bool b3) : int. Name: inferred-high. Needs a script thread: refused.</summary>
        public const ulong BLIP_ADD_FOR_RADIUS = 0x15c345efbc2ed6f4;
        /// <summary>(int blip, uint (hash) modifierHash) : bool. Name: corroborated.</summary>
        public const ulong BLIP_ADD_MODIFIER = 0x40e921d099d2c9b5;
        /// <summary>(int blip, uint (hash) modifierHash) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong BLIP_REMOVE_MODIFIER = 0xc2873e904fa62842;
        /// <summary>(uint (hash) hash) : void. Name: corroborated.</summary>
        public const ulong RESET_MINIMAP_FOW = 0x9388a28d14c34cc7;
        /// <summary>(uint (hash) minimapProp, float x, float y, int i3, int p4) : void. Name: guide.</summary>
        public const ulong _ADD_PROP_TO_MINIMAP = 0x57744004ec6defa2;
        /// <summary>(uint (hash) styleHash) : int. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _BLIP_ADD_FOR_STYLE = 0x3d69d139c1a6c206;
        /// <summary>(uint (hash) blipHash, int volume, bool b2) : int. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _BLIP_ADD_FOR_VOLUME = 0x5cbbc18f5910f3ab;
        /// <summary>(int blip, uint (hash) styleHash) : bool. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _BLIP_ADD_STYLE = 0x665c250f429d2678;
        /// <summary>(int blip, uint (hash) styleHash) : bool. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _BLIP_SET_STYLE = 0x67b53d6e12269b48;
        /// <summary>(int blip) : bool. Name: guide.</summary>
        public const ulong _CLEAR_BLIP = 0xd1e674fefe46d735;
        /// <summary>() : void. Name: guide.</summary>
        public const ulong _CLEAR_PAUSEMAP_COORDS = 0xbfd357d58360b320;
        /// <summary>() : Vector3. Name: guide.</summary>
        public const ulong _GET_WAYPOINT_COORDS = 0x3c0878c4d64cf2f8;
        /// <summary>(int blip) : bool. Name: guide.</summary>
        public const ulong _IS_BLIP_ATTACHED_TO_ANY_ENTITY = 0x7072a1e116098987;
        /// <summary>(uint (hash) minimapProp) : void. Name: guide.</summary>
        public const ulong _REMOVE_PROP_FROM_MINIMAP = 0x5dd14c111fa80156;
        /// <summary>(bool toggle, uint (hash) p1) : void. Name: guide.</summary>
        public const ulong _SET_MINIMAP_FOW_SHOULD_UPDATE = 0x0815ac2c9cd55ef4;
        /// <summary>(uint (hash) zone) : void. Name: guide.</summary>
        public const ulong _SET_MINIMAP_ZONE = 0x439336ff59a81362;
        /// <summary>(Vector3 coords, float radius, bool b2) : void. Name: guide.</summary>
        public const ulong _SET_PAUSEMAP_COORDS_WITH_RADIUS = 0xb8d738a41f77b3e7;
        /// <summary>(uint (hash) typeHash, Entity entity, float f2) : void. Name: guide.</summary>
        public const ulong _TRIGGER_SONAR_BLIP_ON_ENTITY = 0x5a3b2836f385dd76;
    }
    public static class MISC
    {
        /// <summary>(Vector3 coords, float radius, int flag) : void. Name: corroborated.</summary>
        public const ulong CLEAR_AREA = 0x15882a4ec477d569;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong CLEAR_OVERRIDE_WEATHER = 0x9001c33c7f5c670e;
        /// <summary>() : void. Name: inferred-medium.</summary>
        public const ulong CLEAR_SCENARIO_SPAWN_HISTORY = 0x06f0f25ce8aa699a;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong CLEAR_WEATHER_TYPE_PERSIST = 0xece1b51627a201a3;
        /// <summary>(int incidentId) : void. Name: corroborated.</summary>
        public const ulong DELETE_INCIDENT = 0x9551f511a302f0f2;
        /// <summary>(struct args) : void. Name: corroborated.</summary>
        public const ulong FIRE_SINGLE_BULLET = 0x95d5986334365de0;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong FORCE_LIGHTNING_FLASH = 0xaef05f7fc9624a4d;
        /// <summary>(float x1, float y1, float x2, float y2) : float. Name: corroborated.</summary>
        public const ulong GET_ANGLE_BETWEEN_2D_VECTORS = 0x79f684442f201e3b;
        /// <summary>() : float. Name: inferred-medium.</summary>
        public const ulong GET_CITY_DENSITY = 0x026ae368712401da;
        /// <summary>(Vector3 vec0, Vector3 vec1, Vector3 vec2, bool clamp) : Vector3. Name: corroborated.</summary>
        public const ulong GET_CLOSEST_POINT_ON_LINE = 0x65313a107c5339a2;
        /// <summary>(Ped ped, uint (hash) weaponHash, float distance, out Vector3 outCoords, bool p4, bool mustBeOwnedByThisPed) : bool. Name: corroborated.</summary>
        public const ulong GET_COORDS_OF_PROJECTILE_TYPE_WITHIN_DISTANCE = 0x97efad2028c369f5;
        /// <summary>(out hash weatherType1, out hash weatherType2, out Vector3 percentWeather2) : void. Name: corroborated.</summary>
        public const ulong GET_CURR_WEATHER_STATE = 0xcbd0eb0df539864d;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_FRAME_COUNT = 0x030eff3e882056a7;
        /// <summary>() : float. Name: verified-high.</summary>
        public const ulong GET_FRAME_TIME = 0xeb31c3c7a18dfdd6;
        /// <summary>() : int. Name: verified-high.</summary>
        public const ulong GET_GAME_TIMER = 0x582c0998b0981713;
        /// <summary>(Vector3 coords, out Vector3 groundZ, out Vector3 normal) : bool. Name: corroborated.</summary>
        public const ulong GET_GROUND_Z_AND_NORMAL_FOR_3D_COORD = 0x9ce61954d5d63565;
        /// <summary>(string string) : uint (hash). Name: inferred-medium.</summary>
        public const ulong GET_HASH_KEY = 0x36d40bf6d8ea1b16;
        /// <summary>(float dx, float dy) : float. Name: corroborated.</summary>
        public const ulong GET_HEADING_FROM_VECTOR_2D = 0x06d8e39dc72adfd0;
        /// <summary>(Vector3 vec0, Vector3 vec1, Vector3 vec2, Vector3 vec3, out float p12) : bool. Name: corroborated.</summary>
        public const ulong GET_LINE_PLANE_INTERSECTION = 0x3bd7da745495fb31;
        /// <summary>(uint (hash) modelHash, out Vector3 minimum, out Vector3 maximum) : void. Name: corroborated.</summary>
        public const ulong GET_MODEL_DIMENSIONS = 0x2fab58182347222a;
        /// <summary>() : uint (hash). Name: corroborated.</summary>
        public const ulong GET_NEXT_WEATHER_TYPE_HASH_NAME = 0x09d5557caefde2c9;
        /// <summary>() : uint (hash). Name: corroborated.</summary>
        public const ulong GET_PREV_WEATHER_TYPE_HASH_NAME = 0x4358cd16b414bd51;
        /// <summary>(Ped ped, uint (hash) weaponHash, float distance, out Vector3 outCoords, struct outProjectile, bool p5, bool mustBeOwnedByThisPed) : bool. Name: inferred-medium.</summary>
        public const ulong GET_PROJECTILE_OF_PROJECTILE_TYPE_WITHIN_DISTANCE = 0x9efa59526a876795;
        /// <summary>() : float. Name: corroborated.</summary>
        public const ulong GET_RAIN_LEVEL = 0x3ecfddb46ce4a0b3;
        /// <summary>() : uint (hash). Name: corroborated.</summary>
        public const ulong GET_REAL_WORLD_TIME = 0x7f4740fdd1fc90fb;
        /// <summary>() : float. Name: corroborated.</summary>
        public const ulong GET_SCRIPT_TIME_WITHIN_FRAME_IN_MICROSECONDS = 0x3a7999839cde6897;
        /// <summary>() : float. Name: corroborated.</summary>
        public const ulong GET_SNOW_LEVEL = 0xbe41e8f6e1a28d8f;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_SYSTEM_TIME = 0xe81ca5834180ddab;
        /// <summary>() : float. Name: corroborated.</summary>
        public const ulong GET_SYSTEM_TIME_STEP = 0x51c501e3c0ce8d01;
        /// <summary>() : float. Name: corroborated.</summary>
        public const ulong GET_WIND_SPEED = 0xfbeeaf5b004818b1;
        /// <summary>(Vector3 coords, float radius, bool bIsPlayer, bool bIsEntry) : bool. Name: corroborated.</summary>
        public const ulong HAS_BULLET_IMPACTED_IN_AREA = 0x30bee7eb3eac1a43;
        /// <summary>(Vector3 coords, float radius, bool ownedByPlayer) : bool. Name: corroborated.</summary>
        public const ulong IS_BULLET_IN_AREA = 0x788d286139ad02cf;
        /// <summary>(int incidentId, bool b1) : bool. Name: corroborated.</summary>
        public const ulong IS_INCIDENT_VALID = 0x2beddb95c60d4e45;
        /// <summary>(Vector3 coords, float range, bool p4, bool checkVehicles, bool checkPeds, bool p7, bool p8, Entity ignoreEntity, bool p10) : bool. Name: corroborated.</summary>
        public const ulong IS_POSITION_OCCUPIED = 0xbc7cefea7da35c12;
        /// <summary>(Vector3 vec0, Vector3 vec1, bool ownedByPlayer) : bool. Name: corroborated.</summary>
        public const ulong IS_PROJECTILE_IN_AREA = 0x020376befa4ff9e1;
        /// <summary>(Vector3 vec0, Vector3 vec1, uint (hash) weaponType, bool isPlayer) : bool. Name: corroborated.</summary>
        public const ulong IS_PROJECTILE_TYPE_IN_AREA = 0x1ebdca38fb69a046;
        /// <summary>(Vector3 coords, uint (hash) projectileHash, float radius, bool ownedByPlayer) : bool. Name: corroborated.</summary>
        public const ulong IS_PROJECTILE_TYPE_WITHIN_DISTANCE = 0x26129b3b0ae36455;
        /// <summary>() : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong NETWORK_SET_SCRIPT_IS_SAFE_FOR_NETWORK_GAME = 0x7a229effc2f1539c;
        /// <summary>(int p0) : void. Name: corroborated.</summary>
        public const ulong REMOVE_DISPATCH_SPAWN_BLOCKING_AREA = 0x797223a4b608ae09;
        /// <summary>(uint (hash) weatherType1, uint (hash) weatherType2, float percentWeather2, bool enabled) : void. Name: corroborated.</summary>
        public const ulong SET_CURR_WEATHER_STATE = 0x5e2192a205c1c357;
        /// <summary>(bool toggle) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong SET_GAME_PAUSED = 0xd74e21b50513f772;
        /// <summary>(int level) : void. Name: inferred-medium.</summary>
        public const ulong SET_GRAVITY_LEVEL = 0x469b4d7149a5cd26;
        /// <summary>(bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_MISSION_FLAG = 0xa57d0a7c46c570f5;
        /// <summary>(float intensity) : void. Name: corroborated.</summary>
        public const ulong SET_RAIN = 0xd97cf029e6c203fa;
        /// <summary>(bool p0, bool p1) : void. Name: corroborated.</summary>
        public const ulong SET_RANDOM_WEATHER_TYPE = 0x1354c38d91a58041;
        /// <summary>(bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_STUNT_JUMPS_CAN_TRIGGER = 0x58b086dfd377a745;
        /// <summary>(bool toggle) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong SET_THIS_SCRIPT_CAN_BE_PAUSED = 0x860915e7cdeac891;
        /// <summary>(float timeScale) : void. Name: corroborated.</summary>
        public const ulong SET_TIME_SCALE = 0xaf7ab7a9697d509f;
        /// <summary>(uint (hash) weatherType, bool p1, bool p2, bool transition, float transitionTime, bool b5, bool p5) : void. Name: verified-high.</summary>
        public const ulong SET_WEATHER_TYPE = 0x01f6a4a5a6e8b0e5;
        /// <summary>(float direction) : void. Name: inferred-medium.</summary>
        public const ulong SET_WIND_DIRECTION = 0xa0a82dd5d52bbf6e;
        /// <summary>(float speed) : void. Name: corroborated.</summary>
        public const ulong SET_WIND_SPEED = 0x23fb56602ff3d27d;
        /// <summary>(Vector3 vec0, Vector3 vec1, int damage, bool p7, uint (hash) weaponHash, Ped ownerPed, bool isInvisible, float speed, bool p13) : void. Name: corroborated.</summary>
        public const ulong SHOOT_SINGLE_BULLET_BETWEEN_COORDS = 0x389f90d37989ab34;
        /// <summary>(Vector3 vec0, Vector3 vec1, int damage, bool p7, uint (hash) weaponHash, Ped ownerPed, bool isAudible, float f7, bool isInvisible, Entity entity, Entity p14) : void. Name: corroborated.</summary>
        public const ulong SHOOT_SINGLE_BULLET_BETWEEN_COORDS_IGNORE_ENTITY = 0xf485d0741c588bd1;
        /// <summary>(Vector3 vec0, Vector3 vec1, int damage, bool p7, uint (hash) weaponHash, Ped ownerPed, bool isInvisible, float speed, Entity entity, bool p14, bool p15, bool p17, Entity p20) : void. Name: corroborated.</summary>
        public const ulong SHOOT_SINGLE_BULLET_BETWEEN_COORDS_IGNORE_ENTITY_NEW = 0x8bf8f9b5401a8a91;
        /// <summary>() : bool. Name: inferred-medium.</summary>
        public const ulong SHOULD_USE_METRIC_MEASUREMENTS = 0xfcb571b66b36854d;
        /// <summary>(float strength) : void. Name: inferred-medium.</summary>
        public const ulong WATER_OVERRIDE_SET_STRENGTH = 0x4d39395f74fbe457;
        /// <summary>(int volume) : int. Name: guide.</summary>
        public const ulong _ADD_DISPATCH_SPAWN_BLOCKING_AREA = 0xf7bdebd95d2a5d9d;
        /// <summary>(int volume, int flag) : void. Name: guide.</summary>
        public const ulong _CLEAR_VOLUME_AREA = 0xc681a377d032ad75;
        /// <summary>(int item) : bool. Name: guide.</summary>
        public const ulong _DOES_ITEM_HAVE_VALID_BASE = 0x36387e8742391c9b;
        /// <summary>(Vector3 coords) : void. Name: guide.</summary>
        public const ulong _FORCE_LIGHTNING_FLASH_AT_COORDS = 0x2e86a683986bcac8;
        /// <summary>(int item) : Entity. Name: guide.</summary>
        public const ulong _GET_ENTITY_FROM_ITEM = 0x2b1050f111fb3f50;
        /// <summary>(out hash weather, out hash p1) : void. Name: guide.</summary>
        public const ulong _GET_FORCED_WEATHER = 0x0a2c87b322a9f541;
        /// <summary>() : int. Name: guide.</summary>
        public const ulong _GET_GAME_TIMER_NON_SCALED_CLIPPED = 0xdefc528db7c473ab;
        /// <summary>(Vector3 coords, int flags, int i2, out Vector3 outMaterialHash, 16 bytes entity4) : bool. Name: guide.</summary>
        public const ulong _GET_GROUND_Z_AND_MATERIAL_FOR_3D_COORD = 0x004f7197441a49c1;
        /// <summary>(int handle) : uint (hash). Name: guide.</summary>
        public const ulong _GET_ITEM_TYPE = 0x87206aac2372d00b;
        /// <summary>(Entity entity, bool p1, bool p2) : int. Name: guide.</summary>
        public const ulong _GET_NUMBER_OF_BULLETS_IMPACTED_ENTITY = 0x5b021ae768fcc610;
        /// <summary>(int item) : Object. Name: guide.</summary>
        public const ulong _GET_OBJECT_FROM_INDEXED_ITEM = 0xafe31a23e7fecc6d;
        /// <summary>(int item) : Ped. Name: guide.</summary>
        public const ulong _GET_PED_FROM_INDEXED_ITEM = 0xbf98232bc004eaac;
        /// <summary>(int p0) : int. Name: guide.</summary>
        public const ulong _GET_STATUS_OF_SAVEGAME_OPERATION = 0x086ac7eae4f9a5d4;
        /// <summary>(int item) : Vehicle. Name: guide.</summary>
        public const ulong _GET_VEHICLE_FROM_INDEXED_ITEM = 0xe8c8e64c1a873751;
        /// <summary>(int p0) : bool. Name: guide.</summary>
        public const ulong _QUEUE_SAVEGAME_OPERATION = 0x25b9a814d864f969;
        /// <summary>(bool toggle) : void. Name: guide.</summary>
        public const ulong _SET_WEATHER_TYPE_FROZEN = 0x247eeb5028b53208;
        /// <summary>() : bool. Name: guide.</summary>
        public const ulong _SHOULD_USE_24_HOUR_CLOCK = 0xcba0bb22fe8830df;
        /// <summary>() : bool. Name: guide.</summary>
        public const ulong _SHOULD_USE_METRIC_MEASUREMENTS_2 = 0x45adeef5a743238a;
        /// <summary>() : bool. Name: guide.</summary>
        public const ulong _SHOULD_USE_METRIC_TEMPERATURE = 0x8a4554b000b550cd;
        /// <summary>() : bool. Name: guide.</summary>
        public const ulong _SHOULD_USE_METRIC_WEIGHT = 0x1247a15d70dbea80;
    }
    public static class NETWORK
    {
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_NETWORK_TIME = 0x605594b785ab7801;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_NETWORK_TIME_ACCURATE = 0x06dff16076fdc044;
        /// <summary>(int timeA, int timeB) : int. Name: corroborated.</summary>
        public const ulong GET_TIME_DIFFERENCE = 0xe2b9000f5d3903fc;
        /// <summary>(struct gamerHandle1, struct gamerHandle2) : bool. Name: corroborated.</summary>
        public const ulong NETWORK_ARE_HANDLES_THE_SAME = 0x1eef0de8a8245fb6;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong NETWORK_CAN_BAIL = 0x7b86339ea7f31bbc;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong NETWORK_CHECK_ACCESS_AND_ALERT_IF_FAIL = 0x8b21e109d57eed56;
        /// <summary>(Entity entity) : int. Name: corroborated.</summary>
        public const ulong NETWORK_GET_ENTITY_IS_NETWORKED = 0xb8623387387d86a6;
        /// <summary>(struct gamerHandle) : void. Name: corroborated.</summary>
        public const ulong NETWORK_GET_LOCAL_HANDLE = 0x94993271179fae87;
        /// <summary>(struct gamerHandle) : int. Name: corroborated.</summary>
        public const ulong NETWORK_GET_PLAYER_FROM_GAMER_HANDLE = 0x0a5f5b6231a09763;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong NETWORK_GET_PLAYER_INDEX_FROM_PED = 0xda9efd8793f1d1fe;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong NETWORK_GET_THIS_SCRIPT_IS_NETWORK_SCRIPT = 0x9616aca1d6ef9966;
        /// <summary>(int friendIndex, struct gamerHandle) : void. Name: corroborated.</summary>
        public const ulong NETWORK_HANDLE_FROM_FRIEND = 0x281e882d2ba347e8;
        /// <summary>(string memberId, int gamerHandleSize) : void. Name: corroborated.</summary>
        public const ulong NETWORK_HANDLE_FROM_MEMBER_ID = 0x29e1a3b35f02de41;
        /// <summary>(long player, struct gamerHandle) : void. Name: corroborated.</summary>
        public const ulong NETWORK_HANDLE_FROM_PLAYER = 0x938c494cc7714d47;
        /// <summary>(string userId, int gamerHandleSize) : void. Name: corroborated.</summary>
        public const ulong NETWORK_HANDLE_FROM_USER_ID = 0x078513a3232ae227;
        /// <summary>(struct gamerHandle) : uint (hash). Name: corroborated.</summary>
        public const ulong NETWORK_HASH_FROM_GAMER_HANDLE = 0x30d35713a7a8a53c;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong NETWORK_HAS_AGE_RESTRICTIONS = 0x766b9df8ecac0781;
        /// <summary>(Entity entity0) : int. Name: corroborated.</summary>
        public const ulong NETWORK_HAS_CONTROL_OF_NETWORK_ID = 0x1fdeae79b2c9f8f0;
        /// <summary>(struct gamerHandle) : bool. Name: corroborated.</summary>
        public const ulong NETWORK_IS_HANDLE_VALID = 0xf571becc908646c4;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong NETWORK_IS_HOST_OF_THIS_SCRIPT = 0x19f9e54a7c32665e;
        /// <summary>(int i0) : bool. Name: corroborated.</summary>
        public const ulong NETWORK_IS_PLAYER_ACTIVE = 0x968c1eca47202cf2;
        /// <summary>(int i0) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong NETWORK_IS_PLAYER_A_PARTICIPANT = 0x4834287bc35a7093;
        /// <summary>(int i0) : bool. Name: corroborated.</summary>
        public const ulong NETWORK_IS_PLAYER_INDEX_VALID = 0xa1256e98daa5a109;
        /// <summary>(Entity entity0) : void. Name: corroborated.</summary>
        public const ulong NETWORK_REQUEST_CONTROL_OF_NETWORK_ID = 0xd050042f598f4c99;
        /// <summary>(Vector3 coords, float heading, int p4, bool p5, Entity p6, bool p7) : void. Name: corroborated.</summary>
        public const ulong NETWORK_RESURRECT_LOCAL_PLAYER = 0x557c530415dc3b61;
        /// <summary>(bool toggle) : void. Name: corroborated.</summary>
        public const ulong NETWORK_SET_SCRIPT_READY_FOR_EVENTS = 0xc7a904df8538adef;
        /// <summary>(int flags) : void. Name: corroborated.</summary>
        public const ulong NETWORK_SPAWN_CONFIG_SET_FLAGS = 0xdabc8a2006b5f2a4;
        /// <summary>(float offset) : void. Name: corroborated.</summary>
        public const ulong NETWORK_SPAWN_CONFIG_SET_GROUND_TO_ROOT_OFFSET = 0x0951d0cba6a88866;
        /// <summary>(uint (hash) p0, float p1) : void. Name: corroborated.</summary>
        public const ulong NETWORK_SPAWN_CONFIG_SET_TUNING_FLOAT = 0x84673f72f9f7cd90;
        /// <summary>(uint (hash) tunableContext, uint (hash) tunableName, bool defaultValue) : bool. Name: guide-order-conflict.</summary>
        public const ulong NETWORK_TRY_ACCESS_TUNABLE_BOOL_HASH = 0x5662b4d94d52a2d6;
        /// <summary>(uint (hash) tunableContext, uint (hash) tunableName, int defaultValue) : int. Name: guide-order-conflict.</summary>
        public const ulong NETWORK_TRY_ACCESS_TUNABLE_INT_HASH = 0xc98e688b5da1ff94;
        /// <summary>(Entity entity) : void. Name: corroborated.</summary>
        public const ulong NETWORK_UNREGISTER_NETWORKED_ENTITY = 0x446fc7298c97197c;
        /// <summary>(Object entity) : void. Name: inferred-medium.</summary>
        public const ulong NETWORK_USE_LOGARITHMIC_BLENDING_THIS_FRAME = 0xbe5aa4907b9d41dc;
        /// <summary>() : void. Name: inferred-medium.</summary>
        public const ulong RELEASE_ALL_COMMERCE_ITEM_IMAGES = 0x5b9ddc114b38f026;
        /// <summary>(long entity, long ped) : void. Name: corroborated.</summary>
        public const ulong REMOVE_ALL_STICKY_BOMBS_FROM_ENTITY = 0x47d536f28eaeca0b;
        /// <summary>(Entity entity0, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_NETWORK_ID_EXISTS_ON_ALL_MACHINES = 0x77059c371fa17e57;
        /// <summary>(Entity entity0) : int. Name: guide.</summary>
        public const ulong _NETWORK_GET_PLAYER_OWNER_OF_NETWORK_ID = 0xbc36a7c1593f878b;
        /// <summary>(long any0, long any1, long any2, long any3, struct ref4, long any5, long any6, long any7, struct args, long any9, long any10, long any11) : void. Name: guide.</summary>
        public const ulong _NETWORK_RESURRECT_LOCAL_PLAYER_2 = 0x38a1a230beab4827;
        /// <summary>(int waterDepthLevel) : void. Name: guide.</summary>
        public const ulong _NETWORK_SPAWN_CONFIG_SET_LEVEL_WATER_DEPTH = 0x6eefbf06423398e4;
    }
    public static class OBJECT
    {
        /// <summary>(Entity p0, bool p1) : void. Name: guide-order-conflict. Needs a script thread: refused.</summary>
        public const ulong BLOCK_PICKUP_FROM_PLAYER_COLLECTION = 0x8f449242470af9df;
        /// <summary>(uint (hash) pickupHash, Vector3 coords, uint (hash) flags, int p5, bool p6, uint (hash) modelHash, int p8, float p9, Entity entity8, int p10) : 16 bytes. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong CREATE_PICKUP = 0xc22a05a7045f73af;
        /// <summary>(struct object) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong DELETE_OBJECT = 0x78dd3d9c6ce6ebd9;
        /// <summary>(Vector3 coords, float radius, uint (hash) hash, bool p5) : bool. Name: corroborated.</summary>
        public const ulong DOES_OBJECT_OF_TYPE_EXIST_AT_COORDS = 0x0be8dec0405b71d0;
        /// <summary>(16 bytes pickup) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong DOES_PICKUP_EXIST = 0x52bf8b2e503e358a;
        /// <summary>(Object pickupObject) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong DOES_PICKUP_OBJECT_EXIST = 0x0825515c26104924;
        /// <summary>(long p0) : bool. Name: corroborated.</summary>
        public const ulong DOOR_SYSTEM_GET_IS_PHYSICS_LOADED = 0x03f702cb2068322b;
        /// <summary>(Object object) : void. Name: corroborated.</summary>
        public const ulong FIX_OBJECT_FRAGMENT = 0xb83742ea063e97ec;
        /// <summary>(Entity entity0, float radius, uint (hash) modelHash, bool isMission, bool p6, bool p7) : Object. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong GET_CLOSEST_OBJECT_OF_TYPE = 0xb6c9bc961ebc05dd;
        /// <summary>(Object object0, bool p0, bool p1) : float. Name: corroborated.</summary>
        public const ulong GET_OBJECT_FRAGMENT_DAMAGE_HEALTH = 0x6472fa69490402f8;
        /// <summary>(Object object) : int. Name: inferred-medium.</summary>
        public const ulong GET_OBJECT_TINT_INDEX = 0x04745bdc452b1af1;
        /// <summary>(Vector3 vec0, float xPos, Vector3 vec2) : Vector3. Name: corroborated.</summary>
        public const ulong GET_OFFSET_FROM_COORD_AND_HEADING_IN_WORLD_COORDS = 0x1fca5ecce9c1dad2;
        /// <summary>(16 bytes pickup) : Object. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong GET_PICKUP_OBJECT = 0x9cf4da51af6643aa;
        /// <summary>(Object object, bool p1) : bool. Name: corroborated.</summary>
        public const ulong HAS_OBJECT_BEEN_BROKEN = 0xb633bc1d754048f3;
        /// <summary>(Object pickupObject, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong HIDE_PORTABLE_PICKUP_WHEN_DETACHED = 0x832176ef02c98921;
        /// <summary>(uint (hash) doorHash) : bool. Name: corroborated.</summary>
        public const ulong IS_DOOR_CLOSED = 0xeeba5eb63ace1175;
        /// <summary>(Entity entity0, Vector3 vec1, Vector3 vec2, float width, bool debug, bool includeZ) : bool. Name: corroborated.</summary>
        public const ulong IS_POINT_IN_ANGLED_AREA = 0x77c1b37ed58f4517;
        /// <summary>(Object object) : void. Name: corroborated.</summary>
        public const ulong ONLY_CLEAN_UP_OBJECT_WHEN_OUT_OF_RANGE = 0x0e606d855241b7f6;
        /// <summary>(Object object, bool b1, bool p1) : bool. Name: corroborated.</summary>
        public const ulong PLACE_OBJECT_ON_GROUND_PROPERLY = 0x11df055ca757af15;
        /// <summary>(Object object, bool p1, bool p2) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong PREVENT_COLLECTION_OF_PORTABLE_PICKUP = 0x91d6bfdc6d5104a0;
        /// <summary>(long object) : void. Name: inferred-medium.</summary>
        public const ulong REMOVE_OBJECT_HIGH_DETAIL_MODEL = 0x9c50ea5369f459d8;
        /// <summary>(16 bytes pickup) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REMOVE_PICKUP = 0x5132d54dcd772753;
        /// <summary>(Object object, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_ACTIVATE_OBJECT_PHYSICS_AS_SOON_AS_IT_IS_UNFROZEN = 0x106f150abf9ec807;
        /// <summary>(Object object, bool toggle) : void. Name: guide-order-conflict.</summary>
        public const ulong SET_CUTSCENES_WEAPON_FLASHLIGHT_ON_THIS_FRAME = 0xe5a04550431a6ac8;
        /// <summary>(Vector3 coords, float p3) : void. Name: corroborated.</summary>
        public const ulong SET_FORCE_OBJECT_THIS_FRAME = 0x791b61620ac7f7e6;
        /// <summary>(Object object, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_OBJECT_ALLOW_LOW_LOD_BUOYANCY = 0x34c22e2db27629f8;
        /// <summary>(Object object, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_OBJECT_FORCE_VEHICLES_TO_AVOID = 0x309b4c55880cc0d3;
        /// <summary>(Object pickup, float f1) : void. Name: inferred-medium.</summary>
        public const ulong SET_OBJECT_GLOW_IN_SAME_TEAM = 0x9cd391093154ab0b;
        /// <summary>(Object object, float weight, float p2, Vector3 vec3, Vector3 vec4, float p9, float p10, float buoyancy) : void. Name: corroborated.</summary>
        public const ulong SET_OBJECT_PHYSICS_PARAMS = 0x218206f00920916f;
        /// <summary>(Object object, bool p1) : void. Name: inferred-medium.</summary>
        public const ulong SET_OBJECT_SPEED_BOOST_AMOUNT = 0x59989637210610e8;
        /// <summary>(Object object, bool enabled) : void. Name: corroborated.</summary>
        public const ulong SET_OBJECT_TAKES_DAMAGE_FROM_COLLIDING_WITH_BUILDINGS = 0xaaef5a2d1490e564;
        /// <summary>(Object object, bool targettable) : void. Name: corroborated.</summary>
        public const ulong SET_OBJECT_TARGETTABLE = 0xf0a5027e758c6e96;
        /// <summary>(Object object, int tintIndex) : void. Name: corroborated.</summary>
        public const ulong SET_OBJECT_TINT_INDEX = 0xacdb2fcc68e25ffa;
        /// <summary>(Entity p0, bool p1) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong SET_PICKUP_NOT_LOOTABLE = 0x0de5f3c56d17809f;
        /// <summary>(long any0, Vector3 vec1, bool b2, bool b3, long any4, bool b5, bool b6, int i7, long any8, int i9) : long. Name: inferred-medium.</summary>
        public const ulong VI_CREATE_OBJECT_ASYNC = 0xb5d931480f975ee7;
        /// <summary>(Object object, int index) : void. Name: guide.</summary>
        public const ulong _DAMAGE_OBJECT_FRAGMENT_BY_INDEX = 0x406466f555530cc3;
        /// <summary>(uint (hash) doorHash, int flag) : bool. Name: guide.</summary>
        public const ulong _DOOR_SYSTEM_CHECK_ACTION_FLAG = 0x4f3fc8d791d557f4;
        /// <summary>(struct ref0) : void. Name: guide.</summary>
        public const ulong _DOOR_SYSTEM_CLEAR_FORCED_OPEN_PLAYER = 0x14f139baadcf40cb;
        /// <summary>(Object object, float scale) : void. Name: guide.</summary>
        public const ulong _SET_OBJECT_BREAK_SCALE = 0xe809a77600466002;
        /// <summary>(Object object, float burnLevel, bool affectAsh) : void. Name: guide.</summary>
        public const ulong _SET_OBJECT_BURN_LEVEL = 0x2324453ad86839cc;
        /// <summary>(Object object, int presetFlags) : void. Name: guide.</summary>
        public const ulong _SET_OBJECT_INTERACTION_PRESET = 0x010c80883550d433;
        /// <summary>(Object object, bool kickable) : void. Name: guide.</summary>
        public const ulong _SET_OBJECT_KICKABLE = 0x2b67d96048fe825b;
        /// <summary>(Object object, bool p1, bool p2) : void. Name: guide.</summary>
        public const ulong _SET_OBJECT_TARGETTABLE_FOCUS = 0xb8e55f715dd8ed17;
    }
    public static class PAD
    {
        /// <summary>(int control, uint (hash) action, bool disableRelatedActions) : void. Name: verified-high.</summary>
        public const ulong DISABLE_CONTROL_ACTION = 0xf863094301664992;
        /// <summary>(int control, uint (hash) action, bool enableRelatedActions) : void. Name: verified-high.</summary>
        public const ulong ENABLE_CONTROL_ACTION = 0xa29b3eaacaeddfda;
        /// <summary>(int control) : int. Name: corroborated.</summary>
        public const ulong GET_CONTROL_HOW_LONG_AGO = 0x6d512745282dd0aa;
        /// <summary>(int control, uint (hash) action) : float. Name: corroborated.</summary>
        public const ulong GET_CONTROL_NORMAL = 0xacd84a9c13c36472;
        /// <summary>(int control, uint (hash) action) : float. Name: corroborated.</summary>
        public const ulong GET_CONTROL_UNBOUND_NORMAL = 0x13adf63aa47b2f63;
        /// <summary>(int control, uint (hash) action) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_CONTROL_VALUE = 0x9792d3d826a18617;
        /// <summary>(int control, uint (hash) action) : bool. Name: verified-high.</summary>
        public const ulong IS_CONTROL_JUST_PRESSED = 0xe224b6d0a7fbe8ef;
        /// <summary>(int control, uint (hash) action) : bool. Name: corroborated.</summary>
        public const ulong IS_CONTROL_JUST_RELEASED = 0x62c7be19af06bfda;
        /// <summary>(int control, uint (hash) action) : bool. Name: verified-high.</summary>
        public const ulong IS_CONTROL_PRESSED = 0x6a8da5b50c5de432;
        /// <summary>(int control, uint (hash) action) : bool. Name: corroborated.</summary>
        public const ulong IS_CONTROL_RELEASED = 0x0c7788229b711c18;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_LOOK_INVERTED = 0xed7ffef28849edac;
        /// <summary>(int control) : int. Name: corroborated.</summary>
        public const ulong IS_USING_KEYBOARD_AND_MOUSE = 0xd81d48e75a8e2b98;
        /// <summary>(int control, int duration, int frequency) : void. Name: corroborated.</summary>
        public const ulong SET_CONTROL_SHAKE = 0xeca72f2ab74c7793;
        /// <summary>(int control, uint (hash) action, float value) : bool. Name: corroborated.</summary>
        public const ulong SET_CONTROL_VALUE_NEXT_FRAME = 0x045c4fa1175da798;
        /// <summary>(int control, uint (hash) action) : void. Name: corroborated.</summary>
        public const ulong SET_INPUT_EXCLUSIVE = 0x11d6124e121b891a;
        /// <summary>(int control) : void. Name: corroborated.</summary>
        public const ulong STOP_CONTROL_SHAKE = 0xa1732372c73e95cf;
    }
    public static class PATHFIND
    {
        /// <summary>(Vector3 vec0, Vector3 vec1, float p6, bool p7, int p8) : int. Name: corroborated.</summary>
        public const ulong ADD_NAVMESH_BLOCKING_OBJECT = 0x91afd0a5032a371f;
        /// <summary>(float x, float y, float radius) : void. Name: inferred-high.</summary>
        public const ulong ADD_NAVMESH_REQUIRED_REGION = 0x3c5403f730dec5a0;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong ARE_ALL_NAVMESH_REGIONS_LOADED = 0xe6b5c5157bea26a4;
        /// <summary>(int p0) : bool. Name: corroborated.</summary>
        public const ulong DOES_NAVMESH_BLOCKING_OBJECT_EXIST = 0xb4ecdc66f1514f24;
        /// <summary>(float x, float y) : float. Name: corroborated.</summary>
        public const ulong GET_APPROX_FLOOR_FOR_POINT = 0xb0d1ae7acc9aee5c;
        /// <summary>(float x, float y) : float. Name: corroborated.</summary>
        public const ulong GET_APPROX_HEIGHT_FOR_POINT = 0x12754704d63db404;
        /// <summary>(Vector3 coords, float p3, bool p4, out Vector3 p6, struct p7, struct p8, 16 bytes entity6, bool p10) : bool. Name: corroborated.</summary>
        public const ulong GET_CLOSEST_ROAD = 0x5a8f016decd0ad44;
        /// <summary>(Vector3 coords, out Vector3 outPosition, out float outHeading, int nodeType, float p6, bool b5) : bool. Name: corroborated.</summary>
        public const ulong GET_CLOSEST_VEHICLE_NODE_WITH_HEADING = 0x34dbccabdc3002b3;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong GET_GPS_BLIP_ROUTE_FOUND = 0x41605ff979625534;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_GPS_BLIP_ROUTE_LENGTH = 0x0a37557a444ba3c3;
        /// <summary>(Vector3 coords, Vector3 desired, int nthClosest, int nodetype, 16 bytes p10, int p11) : bool. Name: corroborated.</summary>
        public const ulong GET_NTH_CLOSEST_VEHICLE_NODE_FAVOUR_DIRECTION = 0x9f9d0eb5d053dca5;
        /// <summary>(Vector3 coords, int nthClosest, out float outHeading, out int outNumLanes, int nodeFlags, float zMeasureMult, bool b6) : int. Name: corroborated.</summary>
        public const ulong GET_NTH_CLOSEST_VEHICLE_NODE_ID_WITH_HEADING = 0x58088992beeb1557;
        /// <summary>(Vector3 coords, int p3, out Vector3 outPosition) : bool. Name: corroborated.</summary>
        public const ulong GET_POSITION_BY_SIDE_OF_ROAD = 0x737ff61be90b904e;
        /// <summary>(Vector3 coords, float radius, bool p4, bool p5, bool p6, out Vector3 outPosition, out int nodeId) : bool. Name: corroborated.</summary>
        public const ulong GET_RANDOM_VEHICLE_NODE = 0xbf48c5826c1f247b;
        /// <summary>(Vector3 coords, bool onGround, out Vector3 outPosition, int flags) : bool. Name: corroborated.</summary>
        public const ulong GET_SAFE_COORD_FOR_PED = 0x75be663549e37178;
        /// <summary>(Vector3 coords, out hash streetName, out hash crossingRoad) : void. Name: corroborated.</summary>
        public const ulong GET_STREET_NAME_AT_COORD = 0x4b3e1b3fd14bef8d;
        /// <summary>(int nodeID) : bool. Name: inferred-medium.</summary>
        public const ulong GET_VEHICLE_NODE_IS_GPS_ALLOWED = 0xb3a68b1c60fdf6f6;
        /// <summary>(int nodeID) : int. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_NODE_IS_SWITCHED_OFF = 0x2083d368d7acc242;
        /// <summary>(int nodeId, out Vector3 outPosition) : void. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_NODE_POSITION = 0xdb211e0471728d00;
        /// <summary>(Vector3 coords, out int density, out int flags) : bool. Name: inferred-medium.</summary>
        public const ulong GET_VEHICLE_NODE_PROPERTIES = 0x578efcbca05a775e;
        /// <summary>(Vector3 vec0, Entity entity1) : bool. Name: corroborated.</summary>
        public const ulong IS_NAVMESH_LOADED_IN_AREA = 0xc06f9d5a07ec3819;
        /// <summary>(Vector3 coords, Vehicle vehicle) : bool. Name: corroborated.</summary>
        public const ulong IS_POINT_ON_ROAD = 0x03ac94f6eda40b54;
        /// <summary>(int vehicleNodeId) : bool. Name: corroborated.</summary>
        public const ulong IS_VEHICLE_NODE_ID_VALID = 0x0b0f4c34a7d65fd5;
        /// <summary>(Ped ped, Vector3 vec1, Vector3 vec2, int bitFlag) : int. Name: corroborated.</summary>
        public const ulong NAVMESH_REQUEST_PATH = 0x5dbfbfc6cb70dee3;
        /// <summary>(struct p0) : void. Name: corroborated.</summary>
        public const ulong REMOVE_NAVMESH_BLOCKING_OBJECT = 0x6a6a83f1b9c66587;
        /// <summary>(int p0) : float. Name: inferred-medium.</summary>
        public const ulong SIMULATED_ROUTE_GET_ETA = 0x6111fbb121476ee9;
        /// <summary>(int p0) : bool. Name: corroborated.</summary>
        public const ulong SIMULATED_ROUTE_IS_LOADED = 0xc3486628dbf6eafb;
        /// <summary>(int p0, Vector3 vec1, Vector3 vec2, float p7, int p8) : void. Name: corroborated.</summary>
        public const ulong UPDATE_NAVMESH_BLOCKING_OBJECT = 0xc0d6f978ef6166c8;
        /// <summary>(int volume, int flags) : bool. Name: guide.</summary>
        public const ulong _ADD_NAVMESH_BLOCKING_VOLUME = 0xd0dd7829e638a982;
        /// <summary>(int nodeId, Vector3 coords, out Vector3 outCoords, out float heading) : void. Name: guide.</summary>
        public const ulong _GET_SPAWN_DATA_FOR_ROAD_NODE = 0xa4747b395c86e46e;
        /// <summary>(string name) : int. Name: guide.</summary>
        public const ulong _NAVMESH_ACTIVATE_SWAP = 0x26dea6ed83ccb00b;
        /// <summary>(int path) : bool. Name: guide.</summary>
        public const ulong _NAVMESH_CLEAR_REQUESTED_PATH = 0x00888bd299e44e1e;
        /// <summary>(string name) : int. Name: guide.</summary>
        public const ulong _NAVMESH_DEACTIVATE_SWAP = 0xfc4479f9ad84683d;
        /// <summary>(string name) : bool. Name: guide.</summary>
        public const ulong _NAVMESH_IS_SWAP_ACTIVE = 0xea91a0bba53f6bb3;
        /// <summary>(int path) : int. Name: guide.</summary>
        public const ulong _NAVMESH_REQUESTED_PATH_NUM_WAYPOINTS = 0xf8fc2dd02b8f8da1;
        /// <summary>(int path) : uint (hash). Name: guide.</summary>
        public const ulong _NAVMESH_REQUESTED_PATH_QUERY_STATUS = 0x11dd6e37c5f07d09;
        /// <summary>(int path) : bool. Name: guide.</summary>
        public const ulong _NAVMESH_REQUESTED_PATH_WAYPOINTS_FOUND = 0xbef1499677ff8891;
        /// <summary>(int path) : int. Name: guide.</summary>
        public const ulong _NAVMESH_REQUESTED_PATH_WAYPOINTS_TERRAIN = 0x549d840509e30121;
        /// <summary>(int path, int waypointIndex) : Vector3. Name: guide.</summary>
        public const ulong _NAVMESH_REQUESTED_PATH_WAYPOINT_BY_INDEX = 0x51a93756bcf07ce6;
        /// <summary>(int volume) : void. Name: guide.</summary>
        public const ulong _REMOVE_NAVMESH_BLOCKING_VOLUME = 0x3846911dd3783c1e;
        /// <summary>(Vector3 vec0, Vector3 vec1) : int. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _SIMULATED_ROUTE_CREATE = 0x547c02b702a44ca5;
        /// <summary>(int p0) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _SIMULATED_ROUTE_DELETE = 0x04d9119ab6f82f1b;
        /// <summary>(int p0) : bool. Name: guide.</summary>
        public const ulong _SIMULATED_ROUTE_EXISTS = 0x7280a1f49a57e694;
    }
    public static class PED
    {
        /// <summary>(int name, out hash groupHash) : bool. Name: inferred-medium. Needs a script thread: refused.</summary>
        public const ulong ADD_RELATIONSHIP_GROUP = 0xd6a6dbc9c781cf9a;
        /// <summary>(Ped ped, int damageAmount, int p2, Entity entity3, bool p3, uint (hash) weaponType) : void. Name: corroborated.</summary>
        public const ulong APPLY_DAMAGE_TO_PED = 0x29c0e72b968ea831;
        /// <summary>(Ped ped, float p1, float p2, float p3, float p4) : void. Name: inferred-medium.</summary>
        public const ulong APPLY_PED_BLOOD_DAMAGE_BY_ZONE = 0x4d5d9df525455468;
        /// <summary>(Ped ped, uint (hash) damagePackHash, float damage, float mult) : void. Name: corroborated.</summary>
        public const ulong APPLY_PED_DAMAGE_PACK = 0x7734f6c0b9206e78;
        /// <summary>(Ped ped, Ped target) : bool. Name: corroborated.</summary>
        public const ulong CAN_PED_IN_COMBAT_SEE_TARGET = 0x9ef2f8de152bd21c;
        /// <summary>(Ped ped, Ped targetPed) : uint (hash). Name: corroborated.</summary>
        public const ulong CAN_PED_SEE_PED_CACHED = 0x7d27c5cf626b8c34;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong CLEAR_FACIAL_IDLE_ANIM_OVERRIDE = 0xe114e7d08d9da933;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong CLEAR_PED_BLOOD_DAMAGE = 0x5a5ba7e8701dd98a;
        /// <summary>(Ped ped, int p1) : void. Name: corroborated.</summary>
        public const ulong CLEAR_PED_BLOOD_DAMAGE_BY_ZONE = 0xabf7260ba91c4873;
        /// <summary>(Ped ped, int p1, int p2) : void. Name: corroborated.</summary>
        public const ulong CLEAR_PED_DAMAGE_DECAL_BY_ZONE = 0x1033b5d5adc38651;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong CLEAR_PED_ENV_DIRT = 0x597bad5a9a7a26aa;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong CLEAR_PED_WETNESS = 0x255bc181638df889;
        /// <summary>(Ped ped, uint (hash) blockingFlag) : void. Name: corroborated.</summary>
        public const ulong CLEAR_RAGDOLL_BLOCKING_FLAGS = 0x302ff5b42792efe0;
        /// <summary>(Ped ped, uint (hash) flag) : int. Name: corroborated.</summary>
        public const ulong COUNT_PEDS_IN_COMBAT_WITH_TARGET = 0x72fb8748abf848d7;
        /// <summary>(Ped ped, Vector3 coords, float radius, int flag) : int. Name: corroborated.</summary>
        public const ulong COUNT_PEDS_IN_COMBAT_WITH_TARGET_WITHIN_RADIUS = 0xf54ff834cc94c2df;
        /// <summary>(int unused) : Entity. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong CREATE_GROUP = 0xf011e5c26fc8f141;
        /// <summary>(struct ped) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong DELETE_PED = 0x066c9a3a33f10ebf;
        /// <summary>(Entity entity, bool p1, bool p2) : void. Name: corroborated.</summary>
        public const ulong DETACH_CARRIABLE_ENTITY = 0x7e308d8712ff28d0;
        /// <summary>(Ped ped) : void. Name: inferred-medium.</summary>
        public const ulong DISABLE_PED_HEATSCALE_OVERRIDE = 0xd23837f020f51507;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong DISABLE_PED_INJURED_ON_GROUND_BEHAVIOUR = 0x31dd415d8cc3782b;
        /// <summary>(Entity entity0) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong DOES_GROUP_EXIST = 0x060bf4418394f3dd;
        /// <summary>(Ped ped) : void. Name: inferred-medium.</summary>
        public const ulong DROP_AMBIENT_PROP = 0x16949799d9a3fd3a;
        /// <summary>(Ped ped, uint (hash) weaponHash) : void. Name: guide-order-conflict.</summary>
        public const ulong EXPLODE_PED_HEAD = 0x5c72f0c5d2fa312c;
        /// <summary>(Ped ped, int itemset) : void. Name: corroborated.</summary>
        public const ulong FIND_ALL_ATTACHED_CARRIABLE_ENTITIES = 0xc5bc713f4a53174d;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong FORCE_INSTANT_LEG_IK_SETUP = 0x0592f83b12c38952;
        /// <summary>(Ped ped, bool p1, bool p2) : void. Name: corroborated.</summary>
        public const ulong FORCE_PED_AI_AND_ANIMATION_UPDATE = 0xedb7d5e5ddf7bc7f;
        /// <summary>(Ped ped, uint (hash) motionStateHash, bool shouldReset, int updateState, bool forceAIPreCameraUpdate) : bool. Name: corroborated.</summary>
        public const ulong FORCE_PED_MOTION_STATE = 0xb0a8f2350d769a2f;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong FORCE_PED_TO_OPEN_PARACHUTE = 0xf4b8dddee91bd17f;
        /// <summary>(Vector3 coords, float radius, bool p4, bool p5, struct outPed, bool p7, bool p8, bool p9, bool pedType) : bool. Name: corroborated.</summary>
        public const ulong GET_CLOSEST_PED = 0x58807e9b3cc54789;
        /// <summary>(Ped ped, int p1) : float. Name: corroborated.</summary>
        public const ulong GET_COMBAT_FLOAT = 0xfaf7f6f5ad20075e;
        /// <summary>(Ped ped) : Entity. Name: corroborated.</summary>
        public const ulong GET_CURRENT_TARGET_FOR_PED = 0x6bff5f4a3299015d;
        /// <summary>(Entity entity0, struct p1, out int sizeInMembers) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong GET_GROUP_SIZE = 0xa35f65ba7219601c;
        /// <summary>(Ped ped, Ped player) : bool. Name: inferred-medium.</summary>
        public const ulong GET_IS_PED_RESPONDING_TO_NEGATIVE_INTERACTION = 0x1991f7db3cde4539;
        /// <summary>(Ped ped, Ped player) : bool. Name: inferred-medium.</summary>
        public const ulong GET_IS_PED_RESPONDING_TO_POSITIVE_INTERACTION = 0x14c1554868ed714e;
        /// <summary>(Ped ped) : Ped. Name: corroborated.</summary>
        public const ulong GET_JACK_TARGET = 0x6042cbd2ab795862;
        /// <summary>(Ped ped) : Entity. Name: inferred-medium.</summary>
        public const ulong GET_LOOTING_PICKUP_TARGET_ENTITY = 0x1baf6545a8d34cfd;
        /// <summary>(Ped ped) : Ped. Name: corroborated.</summary>
        public const ulong GET_MELEE_TARGET_FOR_PED = 0xed6802c6e75c1611;
        /// <summary>(Ped ped) : Ped. Name: corroborated.</summary>
        public const ulong GET_PEDS_JACKER = 0x93e1fb3064ed723c;
        /// <summary>(Ped ped) : int. Name: corroborated.</summary>
        public const ulong GET_PED_ACCURACY = 0x1343f329c80b52a9;
        /// <summary>(Entity entity0) : Ped. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong GET_PED_AS_GROUP_LEADER = 0x2a016c13a3319724;
        /// <summary>(Entity entity0, int memberNumber) : Ped. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong GET_PED_AS_GROUP_MEMBER = 0x30dc1268aebaab7c;
        /// <summary>(Ped ped, int variableName) : bool. Name: corroborated.</summary>
        public const ulong GET_PED_BLACKBOARD_SCRIPT_BOOL = 0x6d246732b6ed201b;
        /// <summary>(Ped ped, int variableName) : float. Name: corroborated.</summary>
        public const ulong GET_PED_BLACKBOARD_SCRIPT_FLOAT = 0xbacee1485d602ff2;
        /// <summary>(Ped ped, int variableName) : int. Name: corroborated.</summary>
        public const ulong GET_PED_BLACKBOARD_SCRIPT_INT = 0x67070f9848e46e4c;
        /// <summary>(Ped ped, int boneId, Vector3 offset) : Vector3. Name: corroborated.</summary>
        public const ulong GET_PED_BONE_COORDS = 0xbf1794b1e83f8039;
        /// <summary>(Ped ped, int boneId) : int. Name: corroborated.</summary>
        public const ulong GET_PED_BONE_INDEX = 0x41a551cec0bd72f7;
        /// <summary>(Ped ped) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_PED_CAUSE_OF_DEATH = 0x4d2d23a6e9001bd5;
        /// <summary>(Ped ped) : int. Name: corroborated.</summary>
        public const ulong GET_PED_COMBAT_MOVEMENT = 0x03514c0a2156dbed;
        /// <summary>(Ped ped) : int. Name: corroborated.</summary>
        public const ulong GET_PED_COMBAT_RANGE = 0x2471d05f0626080d;
        /// <summary>(Ped ped, int flagId) : bool. Name: corroborated.</summary>
        public const ulong GET_PED_CONFIG_FLAG = 0x376d4aec811acee7;
        /// <summary>(Entity entity0, Ped ped) : int. Name: inferred-medium. Needs a script thread: refused.</summary>
        public const ulong GET_PED_CROUCH_MOVEMENT = 0x294d59b6750719b8;
        /// <summary>(Ped ped, out Vector3 speedX, out Vector3 speedY) : bool. Name: corroborated.</summary>
        public const ulong GET_PED_CURRENT_MOVE_BLEND_RATIO = 0x2d3ac8f409fe9a1e;
        /// <summary>(Ped ped, bool p1) : Vector3. Name: corroborated.</summary>
        public const ulong GET_PED_DEFENSIVE_AREA_POSITION = 0x9226b32ec3f94787;
        /// <summary>(Ped ped) : int. Name: corroborated.</summary>
        public const ulong GET_PED_GRAPPLE_STATE = 0x68e5597fdcee0ea2;
        /// <summary>(Ped ped) : Entity. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong GET_PED_GROUP_INDEX = 0x4b18598a0e9d1ecc;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong GET_PED_IS_BEING_GRAPPLED = 0x4a74fbeac42030da;
        /// <summary>(Ped ped) : bool. Name: inferred-medium.</summary>
        public const ulong GET_PED_IS_DOING_COMBAT_ROLL = 0x1106790c0f3a8b35;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong GET_PED_IS_GRAPPLING = 0xee449c98f1661c40;
        /// <summary>(Ped ped, out int outBone) : bool. Name: corroborated.</summary>
        public const ulong GET_PED_LAST_DAMAGE_BONE = 0x42615b6328a69f09;
        /// <summary>(Ped ped) : int. Name: corroborated.</summary>
        public const ulong GET_PED_MAX_HEALTH = 0x17cdb10cb8ff5be9;
        /// <summary>(Ped ped) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_PED_MONEY = 0x45784518c096eba4;
        /// <summary>(Ped ped, struct sizeAndPeds, int ignore) : void. Name: corroborated.</summary>
        public const ulong GET_PED_NEARBY_PEDS = 0x8173b594dc070a03;
        /// <summary>(Ped ped, struct sizeAndVehs) : void. Name: corroborated.</summary>
        public const ulong GET_PED_NEARBY_VEHICLES = 0x05def27d30079634;
        /// <summary>(Ped ped) : int. Name: corroborated.</summary>
        public const ulong GET_PED_PARACHUTE_STATE = 0x833686498630267d;
        /// <summary>(Ped ped) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_PED_RELATIONSHIP_GROUP_DEFAULT_HASH = 0xe84e1c71bd022f0f;
        /// <summary>(Ped ped) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_PED_RELATIONSHIP_GROUP_HASH = 0x9d26a0fb82422fb7;
        /// <summary>(Ped ped) : Entity. Name: corroborated.</summary>
        public const ulong GET_PED_SOURCE_OF_DEATH = 0x147b8d736c3749b2;
        /// <summary>(Ped ped) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_PED_TIME_OF_DEATH = 0xcee51675e1677e84;
        /// <summary>(Ped ped) : float. Name: inferred-medium.</summary>
        public const ulong GET_PED_TO_PLAYER_WEAPON_DAMAGE_MODIFIER = 0x6fc6758e4241eb7c;
        /// <summary>(Ped ped) : float. Name: guide-order-conflict.</summary>
        public const ulong GET_PED_TO_PLAYER_WEAPON_DAMAGE_MODIFIER_F51D = 0xf51d11eb6c918352;
        /// <summary>(Ped ped1, Ped ped2) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_RELATIONSHIP_BETWEEN_PEDS = 0xf1508ede145a52c5;
        /// <summary>(Ped ped) : int. Name: corroborated.</summary>
        public const ulong GET_SEAT_PED_IS_TRYING_TO_ENTER = 0x29be432d90b37a53;
        /// <summary>(Ped ped) : int. Name: corroborated.</summary>
        public const ulong GET_SEAT_PED_IS_USING = 0xddd5ff1ab18934a8;
        /// <summary>(Ped ped, bool b1) : Vehicle. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_PED_IS_ENTERING = 0x27c85a0306d96e51;
        /// <summary>(Ped ped, bool b1) : Vehicle. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_PED_IS_USING = 0xe5d157829f6b52fe;
        /// <summary>(uint (hash) nameHash, Ped ped) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong HAS_MOTION_TYPE_ASSET_LOADED = 0x5e332fcb7ab4364e;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong INSTANTLY_FILL_PED_POPULATION = 0xf06b837eb8a6338c;
        /// <summary>(Ped ped, Vector3 coords, float radius) : bool. Name: corroborated.</summary>
        public const ulong IS_ANY_HOSTILE_PED_NEAR_POINT = 0x4dad90609788d24d;
        /// <summary>(Ped ped) : bool. Name: inferred-medium.</summary>
        public const ulong IS_CONVERSATION_PED_DEAD = 0x97604f3347d5f23a;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_INSTANTLY_FILL_PED_POPULATION_FINISHED = 0x01333ab0f11c0f28;
        /// <summary>(Ped ped) : int. Name: corroborated.</summary>
        public const ulong IS_PED_AIMING_FROM_COVER = 0x95ccff1ac6674ed8;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_A_PLAYER = 0x73934974edacb3cb;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_BEING_JACKED = 0x20e676ec65b6801d;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_BEING_STEALTH_KILLED = 0x2163a20d79c4dc10;
        /// <summary>(Ped ped, int p1) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_BEING_STUNNED = 0x4bec7117b045331c;
        /// <summary>(Ped ped, uint (hash) hash1) : bool. Name: inferred-medium.</summary>
        public const ulong IS_PED_CARRYING_SOMETHING = 0x77eb5c9408e69d2f;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_CLIMBING = 0xb74019dcac1734b0;
        /// <summary>(Ped ped, bool checkMeleeDeathFlags) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_DEAD_OR_DYING = 0x7736afc7cce82124;
        /// <summary>(Ped ped, bool p1) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_DEFENSIVE_AREA_ACTIVE = 0xbabeddb8459c2601;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_DIVING = 0x901064eeaad847db;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_DOING_DRIVEBY = 0xe4070d404d3f7933;
        /// <summary>(Ped ped) : bool. Name: inferred-medium.</summary>
        public const ulong IS_PED_DUCKING = 0x4a3a181499f79ef6;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_ENTERING_ANY_TRANSPORT = 0x06d92cb2e2b94be8;
        /// <summary>(Ped ped, struct evadingEntity) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_EVASIVE_DIVING = 0x91efa767beb9be3d;
        /// <summary>(Ped ped, Ped otherPed, float angle) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_FACING_PED = 0xf5aba55c28e9b624;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_FALLING = 0x0e3b205c046d5efd;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_FALLING_OVER = 0x79213f09c1a6d2fb;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_FATALLY_INJURED = 0xa912a57f27c6baf8;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_FLEEING = 0xc7e07b7d44331ff4;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_GETTING_INTO_A_VEHICLE = 0xa8ddb87144f9d4d4;
        /// <summary>(Ped ped) : int. Name: corroborated.</summary>
        public const ulong IS_PED_GOING_INTO_COVER = 0xc81a652a609a243a;
        /// <summary>(Ped ped, Entity entity1) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong IS_PED_GROUP_LEADER = 0xf3e3d5ca78749769;
        /// <summary>(Ped ped, Entity entity1, bool p2) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong IS_PED_GROUP_MEMBER = 0xcb98ee6e644fe1c7;
        /// <summary>(Ped ped, Vector3 coords, float p4) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_HEADING_TOWARDS_POSITION = 0x8346923f030c85ba;
        /// <summary>(Ped ped) : bool. Name: inferred-medium.</summary>
        public const ulong IS_PED_HELMET_VISOR_UP = 0x9e8c9020c250adbf;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_HUMAN = 0x566d8862467ff9e2;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_INVESTIGATING = 0xadb747c08a7c562c;
        /// <summary>(Ped ped, bool b1, bool b2, bool atGetIn) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_IN_ANY_VEHICLE = 0xe2da35f466854298;
        /// <summary>(Ped ped, Ped target) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_IN_COMBAT = 0x9959d871b7a60e03;
        /// <summary>(Ped ped, bool b1) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_IN_GROUP = 0x2b53008ba76e353a;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_IN_MELEE_COMBAT = 0xe152aea6b1df64d3;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_IN_PARACHUTE_FREE_FALL = 0xf0e3edff82317425;
        /// <summary>(Ped ped, Vehicle vehicle, bool b2, bool b3, bool atGetIn) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_IN_VEHICLE = 0xd86446245c11b5f8;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_JACKING = 0xe2049e25b51b006e;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_JUMPING = 0xff5f4068312543a6;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_JUMPING_OUT_OF_VEHICLE = 0xdfbb49c9bcc22001;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_MALE = 0x8b7745b99260a055;
        /// <summary>(Ped ped, uint (hash) modelHash) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_MODEL = 0xca75a408362aa4e5;
        /// <summary>(Ped ped) : bool. Name: inferred-high.</summary>
        public const ulong IS_PED_ON_ANY_BIKE = 0x94c74948338d2a83;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_ON_FOOT = 0x4c80a64dfe011982;
        /// <summary>(Ped ped, Vehicle vehicle) : bool. Name: guide-order-conflict.</summary>
        public const ulong IS_PED_ON_SPECIFIC_VEHICLE = 0xa650c44d13a0991b;
        /// <summary>(Ped ped, bool p1) : bool. Name: guide-order-conflict.</summary>
        public const ulong IS_PED_ON_VEHICLE = 0x8671a054988dd514;
        /// <summary>(Ped ped, int p1, uint (hash) p2) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_PERFORMING_MELEE_ACTION = 0x0667f0282335e6e2;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_RAGDOLL = 0xa7e3a4aab81b1688;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_READY_TO_RENDER = 0x273014c35f437051;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_RELOADING = 0x739ba6aedb4eff39;
        /// <summary>(Ped ped, uint (hash) eventType) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_RESPONDING_TO_EVENT = 0x8a378f979da488b2;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_RESPONDING_TO_THREAT = 0xbcc0d32988ada440;
        /// <summary>(Ped ped) : bool. Name: inferred-medium.</summary>
        public const ulong IS_PED_RUNNING_MELEE_TASK = 0x72ca8a3b6becd283;
        /// <summary>(Ped ped, bool b1) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_RUNNING_MOBILE_PHONE_TASK = 0x7d0da88ad501ad08;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_SHOOTING = 0x32f80e5ecb9e97d7;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_SITTING_IN_ANY_VEHICLE = 0x124601077d955a79;
        /// <summary>(Ped ped, Vehicle vehicle) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_SITTING_IN_VEHICLE = 0x86dcf03d57f755e2;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_STOPPED = 0x0b475debacf6bb09;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_SWIMMING = 0xed6a4b3d621cd89c;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_SWIMMING_UNDER_WATER = 0xac66d0cb3fdb7965;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_TRYING_TO_ENTER_A_LOCKED_VEHICLE = 0x201a0973bb2d72a2;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_USING_ACTION_MODE = 0x2f7a08baff18cb97;
        /// <summary>(Ped ped, bool b1) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_USING_ANY_SCENARIO = 0x7f07aebca854b5cf;
        /// <summary>(Ped ped, uint (hash) scenarioHash) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_USING_SCENARIO_HASH = 0xa837dd93cb2953ee;
        /// <summary>(Ped ped, Entity entity1) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_USING_THIS_SCENARIO = 0x4994306163abfbe4;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_VAULTING = 0x0a8cf4a1ee838f2e;
        /// <summary>(Ped ped, bool p1, bool p2, bool p3, bool p4) : void. Name: corroborated.</summary>
        public const ulong KNOCK_OFF_PED_PROP = 0xc99ea0b790287e95;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong KNOCK_PED_OFF_VEHICLE = 0x83d657beba443458;
        /// <summary>(Ped ped, int animName, int animDict) : void. Name: corroborated.</summary>
        public const ulong PLAY_FACIAL_ANIM = 0x5363ff121e19a357;
        /// <summary>(Ped ped, float radius, bool b2) : void. Name: corroborated.</summary>
        public const ulong REGISTER_HATED_TARGETS_AROUND_PED = 0x407cab016ddd0cff;
        /// <summary>(Ped ped, Vector3 coords, float radius, bool b3) : void. Name: corroborated.</summary>
        public const ulong REGISTER_HATED_TARGETS_IN_AREA = 0x5c7123a3278c9102;
        /// <summary>(Ped ped, Ped targetPed, bool p2) : void. Name: corroborated.</summary>
        public const ulong REGISTER_TARGET = 0x05cb045dd0da2651;
        /// <summary>(Entity entity0) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REMOVE_GROUP = 0x89508fac714d096f;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong REMOVE_PED_DEFENSIVE_AREA = 0xef8baf568b2b1fd7;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong REMOVE_PED_FROM_GROUP = 0x04eb943d128bff80;
        /// <summary>(Ped ped, bool p1, bool p2) : void. Name: corroborated.</summary>
        public const ulong REMOVE_PED_FROM_MOUNT = 0x3ae77c56acc848de;
        /// <summary>(uint (hash) groupHash) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REMOVE_RELATIONSHIP_GROUP = 0x54c6c25d4945dbbb;
        /// <summary>(int p0, bool p1) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REMOVE_SCENARIO_BLOCKING_AREA = 0x391d6299ce2e948b;
        /// <summary>() : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REMOVE_SCENARIO_BLOCKING_AREAS = 0x756d65b62c8bfe28;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong RESET_AI_MELEE_WEAPON_DAMAGE_MODIFIER = 0x2e29c3c0b91a9583;
        /// <summary>(Ped ped0) : void. Name: inferred-medium.</summary>
        public const ulong RESET_AI_WEAPON_DAMAGE_MODIFIER = 0xe6faef125dae0161;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong RESET_PED_LAST_VEHICLE = 0x9572274444721730;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong RESURRECT_PED = 0x74639fca8e43717c;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong REVIVE_INJURED_PED = 0x773266317275327c;
        /// <summary>(float modifier) : void. Name: corroborated.</summary>
        public const ulong SET_AI_MELEE_WEAPON_DAMAGE_MODIFIER = 0x22be8dab99b9f212;
        /// <summary>(Ped ped0) : void. Name: inferred-medium.</summary>
        public const ulong SET_AI_WEAPON_DAMAGE_MODIFIER = 0x102cf7460e47b459;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_BLOCKING_OF_NON_TEMPORARY_EVENTS = 0x9268240b607556b2;
        /// <summary>(bool p0) : void. Name: corroborated.</summary>
        public const ulong SET_BLOCKING_OF_NON_TEMPORARY_EVENTS_FOR_AMBIENT_PEDS_THIS_FRAME = 0xbb7a09ac66ee0b5d;
        /// <summary>(Ped ped, int combatType, float p2) : void. Name: corroborated.</summary>
        public const ulong SET_COMBAT_FLOAT = 0xbe1267e300be4b4e;
        /// <summary>(Ped ped, float p1) : void. Name: corroborated.</summary>
        public const ulong SET_CORPSE_RAGDOLL_FRICTION = 0x8794e410d8cadcc5;
        /// <summary>(bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_CREATE_RANDOM_COPS = 0xfdb2ac92efd1974d;
        /// <summary>(Ped driver, float ability) : void. Name: corroborated.</summary>
        public const ulong SET_DRIVER_ABILITY = 0xfbd03a3c4e6a0057;
        /// <summary>(Ped driver, float aggressiveness) : void. Name: corroborated.</summary>
        public const ulong SET_DRIVER_AGGRESSIVENESS = 0x35efb1c358ce09f7;
        /// <summary>(Ped driver, float modifier) : void. Name: corroborated.</summary>
        public const ulong SET_DRIVER_RACING_MODIFIER = 0xf15b4d68212a50a5;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_ENABLE_BOUND_ANKLES = 0xa3a703d13ad1f07a;
        /// <summary>(Ped ped, bool p1, bool p2) : void. Name: corroborated.</summary>
        public const ulong SET_ENABLE_HANDCUFFS = 0x2a9abd0520e5074a;
        /// <summary>(Ped ped, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_ENABLE_PED_ENVEFF_SCALE = 0x59a52021d56e49e8;
        /// <summary>(Ped ped, int toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_FORCE_FOOTSTEP_UPDATE = 0x8132d53686975cf3;
        /// <summary>(Entity entity0, int formationType) : void. Name: corroborated.</summary>
        public const ulong SET_GROUP_FORMATION = 0x508173e131d0a03c;
        /// <summary>(Entity entity0, float x, float y, float z) : void. Name: corroborated.</summary>
        public const ulong SET_GROUP_FORMATION_SPACING = 0xb3d736e9e262baff;
        /// <summary>(Entity entity0, float separationRange) : void. Name: corroborated.</summary>
        public const ulong SET_GROUP_SEPARATION_RANGE = 0x73011b1bbefd387a;
        /// <summary>(Ped ped, int ikIndex, Entity entityLookAt, int boneLookAt, Vector3 offset, int p7, int blendInDuration, int blendOutDuration) : void. Name: corroborated.</summary>
        public const ulong SET_IK_TARGET = 0x903113263cd8863e;
        /// <summary>(Ped ped, int lootFlag, bool enabled) : void. Name: guide-order-conflict.</summary>
        public const ulong SET_LOOTING_FLAG = 0xfe4b3f689a960ce5;
        /// <summary>(Ped ped, int accuracy) : void. Name: corroborated.</summary>
        public const ulong SET_PED_ACCURACY = 0xe2b62149851047a3;
        /// <summary>(Ped ped, Entity entity1, bool p2) : void. Name: corroborated.</summary>
        public const ulong SET_PED_AS_GROUP_LEADER = 0xab9a0431d587e69f;
        /// <summary>(Ped ped, Entity entity1) : void. Name: corroborated.</summary>
        public const ulong SET_PED_AS_GROUP_MEMBER = 0x9a24ce4a60cb7f01;
        /// <summary>(Ped ped, float p2) : void. Name: inferred-medium.</summary>
        public const ulong SET_PED_BOUNDS_ORIENTATION = 0xf7bc525d02cea2cf;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_PED_CAN_ARM_IK = 0xec4b37be93c4b292;
        /// <summary>(Ped ped, int state) : void. Name: corroborated.</summary>
        public const ulong SET_PED_CAN_BE_KNOCKED_OFF_VEHICLE = 0xe4b883b7859aca96;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_PED_CAN_BE_TARGETED_WHEN_INJURED = 0x067870a89c73fc4f;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_PED_CAN_HEAD_IK = 0xd3aacf233ee3e7f6;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_PED_CAN_PLAY_AMBIENT_ANIMS = 0x66da58f19c8c2ecb;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_PED_CAN_PLAY_AMBIENT_BASE_ANIMS = 0xeadab8bff14fa7a2;
        /// <summary>(Ped ped, bool p1, int p2) : void. Name: corroborated.</summary>
        public const ulong SET_PED_CAN_PLAY_GESTURE_ANIMS = 0xcdfa7fdb450df3ab;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_PED_CAN_RAGDOLL = 0xa95ab1d54ed7c88f;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_PED_CAN_RAGDOLL_FROM_PLAYER_IMPACT = 0x16f545da2066c11a;
        /// <summary>(Ped pedHandle, Entity entity1, bool toggle) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong SET_PED_CAN_TELEPORT_TO_GROUP_LEADER = 0x4c0db9b8d1d0bdbf;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_PED_CAN_USE_AUTO_CONVERSATION_LOOKAT = 0xf9bcb98713b97913;
        /// <summary>(Ped ped, float value, bool b2) : void. Name: corroborated.</summary>
        public const ulong SET_PED_CAPSULE = 0x137cc21dc9b20a99;
        /// <summary>(Ped ped, int abilityLevel) : void. Name: corroborated.</summary>
        public const ulong SET_PED_COMBAT_ABILITY = 0xc94d0257389dd3f2;
        /// <summary>(Ped ped, int attributeId, bool enabled) : void. Name: corroborated.</summary>
        public const ulong SET_PED_COMBAT_ATTRIBUTES = 0xf86a1fe660886b8c;
        /// <summary>(Ped ped, int combatMovement) : void. Name: corroborated.</summary>
        public const ulong SET_PED_COMBAT_MOVEMENT = 0x65042fa8b2635eff;
        /// <summary>(Ped ped, int combatRange) : void. Name: corroborated.</summary>
        public const ulong SET_PED_COMBAT_RANGE = 0x4dc1b684c39f98b8;
        /// <summary>(Ped ped, int flagId, bool value) : void. Name: corroborated.</summary>
        public const ulong SET_PED_CONFIG_FLAG = 0x40be3b9ce6ec01b3;
        /// <summary>(Ped ped, Vector3 vec1, bool p4) : void. Name: corroborated.</summary>
        public const ulong SET_PED_DEFENSIVE_AREA_DIRECTION = 0xc5b50052bec39389;
        /// <summary>(Ped ped, int volume, bool p2, bool p3, bool p4) : void. Name: corroborated.</summary>
        public const ulong SET_PED_DEFENSIVE_AREA_VOLUME = 0x7ebb327e03c24663;
        /// <summary>(float multiplier) : void. Name: inferred-medium.</summary>
        public const ulong SET_PED_DENSITY_MULTIPLIER_THIS_FRAME = 0x20e10293d13add21;
        /// <summary>(Ped ped, float heading) : void. Name: corroborated.</summary>
        public const ulong SET_PED_DESIRED_HEADING = 0xd557018f55a58131;
        /// <summary>(Ped ped, float intensity) : void. Name: inferred-medium.</summary>
        public const ulong SET_PED_EMISSIVE_SCALE = 0x904a2993ea9f3327;
        /// <summary>(Ped ped, uint (hash) patternHash) : void. Name: corroborated.</summary>
        public const ulong SET_PED_FIRING_PATTERN = 0x5ed52756653a880a;
        /// <summary>(Ped ped, int attributeFlags, bool enable) : void. Name: guide-order-conflict.</summary>
        public const ulong SET_PED_FLEE_ATTRIBUTES = 0x837128368f5d2eec;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_PED_GRAVITY = 0x495269f5600bb849;
        /// <summary>(Ped ped, int index) : void. Name: corroborated.</summary>
        public const ulong SET_PED_GROUP_MEMBER_PASSENGER_INDEX = 0x139430c3f4224726;
        /// <summary>(Ped ped, Vehicle vehicle, int seatIndex) : void. Name: corroborated.</summary>
        public const ulong SET_PED_INTO_VEHICLE = 0x61e3f9c208a4f29d;
        /// <summary>(Ped ped, bool p1) : void. Name: corroborated.</summary>
        public const ulong SET_PED_IS_IGNORED_BY_AUTO_OPEN_DOORS = 0x2291af73cc59f274;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_PED_KEEP_TASK = 0xf043fd1068e2c789;
        /// <summary>(Ped ped, int flagId, bool value) : void. Name: corroborated.</summary>
        public const ulong SET_PED_LASSO_HOGTIE_FLAG = 0xf3e72068519ffbed;
        /// <summary>(Ped ped, int mode) : void. Name: corroborated.</summary>
        public const ulong SET_PED_LEG_IK_MODE = 0x900601423c690a47;
        /// <summary>(Ped ped, int value) : void. Name: corroborated.</summary>
        public const ulong SET_PED_MAX_HEALTH = 0xb0cbe62c0a09c873;
        /// <summary>(Ped ped, float value) : void. Name: inferred-medium.</summary>
        public const ulong SET_PED_MAX_MOVE_BLEND_RATIO = 0xbd882d146bfe0d2d;
        /// <summary>(Ped ped, float value) : void. Name: corroborated.</summary>
        public const ulong SET_PED_MAX_TIME_IN_WATER = 0xf99deec2bc37ae96;
        /// <summary>(Ped ped, float value) : void. Name: corroborated.</summary>
        public const ulong SET_PED_MAX_TIME_UNDERWATER = 0xd7261add945bd73a;
        /// <summary>(Ped ped, int amount) : void. Name: corroborated.</summary>
        public const ulong SET_PED_MONEY = 0x797b3e4a563769f1;
        /// <summary>(Ped ped, float value) : void. Name: corroborated.</summary>
        public const ulong SET_PED_MOVE_RATE_OVERRIDE = 0x5af5c62ef7a407f0;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_PED_PLAYS_HEAD_ON_HORN_ANIM_WHEN_DIES_IN_VEHICLE = 0x58a512c26b26b40e;
        /// <summary>(Ped ped, uint (hash) hash) : void. Name: corroborated.</summary>
        public const ulong SET_PED_RELATIONSHIP_GROUP_DEFAULT_HASH = 0xae786617524c0df9;
        /// <summary>(Ped ped, uint (hash) hash) : void. Name: corroborated.</summary>
        public const ulong SET_PED_RELATIONSHIP_GROUP_HASH = 0x7d62226d37f58b53;
        /// <summary>(Ped ped, int shootRate) : void. Name: corroborated.</summary>
        public const ulong SET_PED_SHOOT_RATE = 0x66f8ad239eb25fdd;
        /// <summary>(Ped ped, Vector3 coords, int lookIntensity) : bool. Name: corroborated.</summary>
        public const ulong SET_PED_SHOULD_PLAY_COMBAT_SCENARIO_EXIT = 0x81c4e1157fdf6d4f;
        /// <summary>(Ped ped, Vector3 coords) : bool. Name: corroborated.</summary>
        public const ulong SET_PED_SHOULD_PLAY_DIRECTED_NORMAL_SCENARIO_EXIT = 0x1f7b846f1396ca14;
        /// <summary>(Ped ped, Vector3 coords, int lookIntensity) : bool. Name: guide-order-conflict.</summary>
        public const ulong SET_PED_SHOULD_PLAY_EMOTIONAL_SCENARIO_EXIT = 0xfe2d22b89d0252a1;
        /// <summary>(Ped ped, Vector3 coords, int lookIntensity) : bool. Name: corroborated.</summary>
        public const ulong SET_PED_SHOULD_PLAY_FLEE_SCENARIO_EXIT = 0x13cce58f11127050;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong SET_PED_SHOULD_PLAY_IMMEDIATE_SCENARIO_EXIT = 0xaddbc5cf0e3fc5ac;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong SET_PED_SHOULD_PLAY_NORMAL_SCENARIO_EXIT = 0xb0d524675c56d663;
        /// <summary>(Ped ped, Vector3 coords, int lookIntensity) : bool. Name: corroborated.</summary>
        public const ulong SET_PED_SHOULD_PLAY_QUICK_SCENARIO_EXIT = 0x6d68ee83b9c7fcbd;
        /// <summary>(Ped ped, Vector3 coords, float radius, bool p5, bool p6, bool p7) : void. Name: corroborated.</summary>
        public const ulong SET_PED_SPHERE_DEFENSIVE_AREA = 0x8c68b7fb62ceae5c;
        /// <summary>(Ped ped, float sweat) : void. Name: corroborated.</summary>
        public const ulong SET_PED_SWEAT = 0xa69c82e0d84fbfa0;
        /// <summary>(Ped ped, int responseType) : void. Name: corroborated.</summary>
        public const ulong SET_PED_TARGET_LOSS_RESPONSE = 0x67dc25b5f8fc46f8;
        /// <summary>(Ped ped, float damageModifier) : void. Name: guide-order-conflict.</summary>
        public const ulong SET_PED_TO_PLAYER_WEAPON_DAMAGE_MODIFIER = 0xee484ef528851b79;
        /// <summary>(Ped ped, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_PED_UPPER_BODY_DAMAGE_ONLY = 0xaa6efd3e734daac3;
        /// <summary>(Ped ped, bool p1, int p2) : void. Name: corroborated.</summary>
        public const ulong SET_PED_USING_ACTION_MODE = 0x1f04ac9828a5330a;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong SET_PED_WETNESS_ENABLED_THIS_FRAME = 0xf84acfe64ab7a1b6;
        /// <summary>(Ped ped, float height) : void. Name: corroborated.</summary>
        public const ulong SET_PED_WETNESS_HEIGHT = 0x2da8e55fbb349bb8;
        /// <summary>(Vector3 coords, float min, float max) : void. Name: inferred-medium.</summary>
        public const ulong SET_POP_CONTROL_SPHERE_THIS_FRAME = 0xc8da141170b917d8;
        /// <summary>(Ped ped, int blockingFlag) : void. Name: corroborated.</summary>
        public const ulong SET_RAGDOLL_BLOCKING_FLAGS = 0x988d727bd996a138;
        /// <summary>(int relationship, uint (hash) group1, uint (hash) group2) : void. Name: corroborated.</summary>
        public const ulong SET_RELATIONSHIP_BETWEEN_GROUPS = 0xc8a5c85240da1476;
        /// <summary>(uint (hash) group, bool p1) : void. Name: inferred-medium.</summary>
        public const ulong SET_RELATIONSHIP_GROUP_AFFECTS_WANTED_LEVEL = 0x72b764c3dfee0542;
        /// <summary>(float multiplier) : void. Name: corroborated.</summary>
        public const ulong SET_SCENARIO_PED_DENSITY_MULTIPLIER_THIS_FRAME = 0x5e3fc76785aa9ebc;
        /// <summary>(Ped ped, float p1) : void. Name: inferred-medium.</summary>
        public const ulong SET_SCRIPTED_ANIM_SEAT_OFFSET = 0xd9020af1fd9c13af;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong SPAWNPOINTS_CANCEL_SEARCH = 0x6b8d5607011b5aba;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong SPAWNPOINTS_GET_NUM_SEARCH_RESULTS = 0x73bb503d59ca3ee4;
        /// <summary>(int randomInt, out Vector3 x, out Vector3 y, out Vector3 z) : void. Name: corroborated.</summary>
        public const ulong SPAWNPOINTS_GET_SEARCH_RESULT = 0x380a916fd7f381c5;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong SPAWNPOINTS_IS_SEARCH_ACTIVE = 0x69ffe0a1c398af96;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong SPAWNPOINTS_IS_SEARCH_COMPLETE = 0xcd5ac2445a790414;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong SPAWNPOINTS_IS_SEARCH_FAILED = 0x57f5e86d0bba2172;
        /// <summary>(Vector3 coords, float width, float p4, int spawnpointsFlag, float p6, int duration, float f6, float p8) : void. Name: corroborated.</summary>
        public const ulong SPAWNPOINTS_START_SEARCH = 0x6f52ad9bd206fc73;
        /// <summary>(Ped ped) : float. Name: corroborated.</summary>
        public const ulong TIME_SINCE_PED_LAST_SHOT = 0x38d4fa96d7a2c93a;
        /// <summary>(long any0, Vector3 vec1, float f2, bool b3, bool b4, bool b5, long any6, long any7, int i8, bool b9, 16 bytes entity10, int i11) : long. Name: inferred-medium. Needs a script thread: refused.</summary>
        public const ulong VI_CREATE_PED_ASYNC = 0x84fac91ed5fe7b56;
        /// <summary>(Ped ped, int index) : float. Name: verified-descriptive.</summary>
        public const ulong VI_GET_PED_VITAL = 0x8a0d044446e8fb87;
        /// <summary>(Ped ped, int index) : float. Name: verified-descriptive.</summary>
        public const ulong VI_GET_PED_VITAL_MAX = 0x9b2b5774602469a3;
        /// <summary>(Ped ped, int allowFlags) : bool. Name: verified-descriptive.</summary>
        public const ulong VI_IS_PED_USABLE = 0x2e7315027b8aad03;
        /// <summary>(Ped ped, float value, int index) : void. Name: verified-descriptive.</summary>
        public const ulong VI_SET_PED_VITAL = 0xc3357af4a6e5dec9;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong WAS_PED_KILLED_BY_STEALTH = 0x588e4fff067ff55e;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong WAS_PED_KILLED_BY_TAKEDOWN = 0xc638cb8380f71d9f;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong WAS_PED_KNOCKED_OUT = 0x153112de9e89808c;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong WAS_PED_SKELETON_UPDATED = 0x1f007aa6ee4b663e;
        /// <summary>(Ped ped, int volume) : int. Name: guide.</summary>
        public const ulong _ADD_PED_STAY_OUT_VOLUME = 0x84cc840f164e97ad;
        /// <summary>(int volume, bool p1, int flag) : int. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _ADD_SCENARIO_BLOCKING_VOLUME = 0x1a24ecd6b3c636a5;
        /// <summary>() : bool. Name: guide.</summary>
        public const ulong _ARE_ALL_AMBIENT_PED_RESERVATIONS_READY = 0x6c11ab8da1bdf00d;
        /// <summary>(int volume, Entity entity, Vector3 offset, Vector3 rot, int p8, bool p9) : void. Name: guide.</summary>
        public const ulong _ATTACH_VOLUME_TO_ENTITY = 0x7587d23f83ff303b;
        /// <summary>(Ped source, Ped listener) : bool. Name: guide.</summary>
        public const ulong _CAN_PED_HEAR_TARGET_PED = 0x5c4fe9fef1561534;
        /// <summary>(Ped ped, float amount) : bool. Name: guide.</summary>
        public const ulong _CHANGE_PED_STAMINA = 0x3f1794613c2b48ab;
        /// <summary>(Ped ped, int p1) : void. Name: guide.</summary>
        public const ulong _CLEAR_PED_COMBAT_STYLE = 0xd7cd496f877ea03a;
        /// <summary>(Ped ped, uint (hash) combatStyleModHash) : void. Name: guide.</summary>
        public const ulong _CLEAR_PED_COMBAT_STYLE_MOD = 0x32834dc6e05ecd34;
        /// <summary>(Ped ped) : void. Name: guide.</summary>
        public const ulong _CLEAR_PED_DESIRED_LOCO_MOTION_TYPE = 0x2705dd77a70824a4;
        /// <summary>(Ped ped, float maxMoveBlendRatio) : float. Name: guide.</summary>
        public const ulong _COMPUTE_PED_MOVE_BLEND_RATIO_FOR_MAX_SPEED = 0xf9862919b940d57e;
        /// <summary>(int volume, Entity entity) : void. Name: guide.</summary>
        public const ulong _DETACH_VOLUME_FROM_ENTITY = 0xe41ac3d7e6368a47;
        /// <summary>(Ped ped, bool enabled, float f2) : void. Name: guide.</summary>
        public const ulong _FAKE_SET_PED_LOCO_INJURED = 0xa7167b7e74c34f7e;
        /// <summary>(Ped ped, Ped pedKiller, uint (hash) weapon) : void. Name: guide.</summary>
        public const ulong _FORCE_PED_DEATH = 0xa2bacc75e3178aaf;
        /// <summary>(Ped ped) : float. Name: guide.</summary>
        public const ulong _GET_ACCURACY_AGAINST_LOCAL_PLAYER_MODIFIER = 0xa68945dd236d8c26;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _GET_BLOCKING_OF_NON_TEMPORARY_EVENTS = 0x0fcd5772d974c514;
        /// <summary>(Entity entity) : Ped. Name: guide.</summary>
        public const ulong _GET_CARRIER_AS_HUMAN = 0x3720ba1186bbc2a9;
        /// <summary>(Entity entity) : Ped. Name: guide.</summary>
        public const ulong _GET_CARRIER_AS_PED = 0x21ffb32bf647c197;
        /// <summary>(Ped ped) : Entity. Name: guide.</summary>
        public const ulong _GET_FIRST_ENTITY_PED_IS_CARRYING = 0xb0d3d66927f932d5;
        /// <summary>(Entity entity0) : int. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _GET_GROUP_FORMATION = 0xff836f94ec5e4f9e;
        /// <summary>(Ped ped, Ped pedInDisputeWith) : bool. Name: guide.</summary>
        public const ulong _GET_IS_PED_IN_DISPUTE_WITH_PED = 0xedfeb46dcceaaf4d;
        /// <summary>() : uint (hash). Name: verified-high.</summary>
        public const ulong _GET_NUM_FREE_SLOTS_IN_PED_POOL = 0x356ea71dcec88712;
        /// <summary>() : uint (hash). Name: guide.</summary>
        public const ulong _GET_NUM_RESERVED_AMBIENT_PEDS_DESIRED = 0x9e355b979d21b90f;
        /// <summary>() : uint (hash). Name: guide.</summary>
        public const ulong _GET_NUM_RESERVED_AMBIENT_PEDS_READY = 0x887e6440a3e97aad;
        /// <summary>(Ped ped, int variableName) : bool. Name: guide.</summary>
        public const ulong _GET_PED_BLACKBOARD_BOOL = 0x67d296bab670d188;
        /// <summary>(Ped ped, int variableName) : float. Name: guide.</summary>
        public const ulong _GET_PED_BLACKBOARD_FLOAT = 0xee704ba1a91a72b2;
        /// <summary>(Ped ped, int variableName) : uint (hash). Name: guide.</summary>
        public const ulong _GET_PED_BLACKBOARD_HASH = 0x4406f5c340a186e4;
        /// <summary>(Ped ped) : uint (hash). Name: guide.</summary>
        public const ulong _GET_PED_BRAWLING_STYLE = 0xbba013ae1394a641;
        /// <summary>(Ped ped, int attributeIndex) : bool. Name: guide.</summary>
        public const ulong _GET_PED_COMBAT_ATTRIBUTE = 0x91d61b1c33d4dfa6;
        /// <summary>(Ped ped) : int. Name: guide.</summary>
        public const ulong _GET_PED_DAMAGE_CLEANLINESS = 0x0174f4b57710012a;
        /// <summary>(Ped ped, bool p1) : int. Name: guide.</summary>
        public const ulong _GET_PED_DEFENSIVE_VOLUME = 0xf87cc96410d19078;
        /// <summary>(Ped ped) : float. Name: guide.</summary>
        public const ulong _GET_PED_DRUNKNESS = 0xb965429790489bbd;
        /// <summary>(Ped ped) : Ped. Name: guide.</summary>
        public const ulong _GET_PED_GRAPPLER = 0x9dd62ce82f48514a;
        /// <summary>(Ped ped) : uint (hash). Name: guide.</summary>
        public const ulong _GET_PED_GRAPPLE_STYLE = 0xf0290c1c8ac4ea52;
        /// <summary>(Ped targetPed, int i1, int flag, int durationMs) : bool. Name: guide.</summary>
        public const ulong _GET_PED_HAS_INTERACTED_WITH_PLAYER = 0xbb4954cb6b81bc0a;
        /// <summary>(Ped ped, int memoryType, int ms) : bool. Name: guide.</summary>
        public const ulong _GET_PED_HAS_SIMPLE_PLAYER_MEMORY_CHANGED = 0x90e268493c66a2c6;
        /// <summary>(Ped ped) : float. Name: guide.</summary>
        public const ulong _GET_PED_HEIGHT = 0x8dee048be2b6e330;
        /// <summary>(Ped ped) : uint (hash). Name: guide.</summary>
        public const ulong _GET_PED_INTERACTION_PERSONALITY = 0x4507736d2852c381;
        /// <summary>(Ped ped) : Object. Name: guide.</summary>
        public const ulong _GET_PED_LAST_DROPPED_HAT = 0x625203bde08eb185;
        /// <summary>(Ped ped) : float. Name: guide.</summary>
        public const ulong _GET_PED_MAX_STAMINA = 0x49ec11aa34bd501d;
        /// <summary>(Ped ped, int propName, bool detachProp) : Entity. Name: guide.</summary>
        public const ulong _GET_PED_REGISTER_PROP = 0x743fff14b2f2d1c2;
        /// <summary>(Ped ped) : float. Name: guide.</summary>
        public const ulong _GET_PED_SEEING_RANGE = 0x9d606df3d4562840;
        /// <summary>(Ped ped) : float. Name: guide.</summary>
        public const ulong _GET_PED_STAMINA = 0x76c5574a88a5e358;
        /// <summary>(Ped ped) : float. Name: guide.</summary>
        public const ulong _GET_STAMINA_DEPLETION_MULTIPLIER = 0xa65f76a47da0922a;
        /// <summary>(Ped ped) : float. Name: guide.</summary>
        public const ulong _GET_STAMINA_RECHARGE_MULTIPLIER = 0x09cb540f1897814d;
        /// <summary>(Ped ped) : float. Name: guide.</summary>
        public const ulong _GET_TOTAL_PED_DAMAGE_FROM_AI = 0xd60941296d371535;
        /// <summary>(Ped ped, int ms) : bool. Name: guide.</summary>
        public const ulong _HAS_PED_BEEN_SHOVED_RECENTLY = 0x9ec01035d60317da;
        /// <summary>(Ped ped, int name) : bool. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _HAS_PED_EMOTIONAL_PRESET_LOADED = 0xd96a260621c6fb4d;
        /// <summary>(Ped ped, float seconds) : bool. Name: guide.</summary>
        public const ulong _HAS_PED_SHOT_RECENTLY = 0x94781dcf48244d67;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _IS_ANIMAL_SKINNED = 0xe63eac6e775aa9b4;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _IS_PED_CLIMBING_LADDER = 0x4972ad4aa69bcbdb;
        /// <summary>(Ped ped) : int. Name: guide.</summary>
        public const ulong _IS_PED_COWERING = 0x0a8fe2eb4f79373f;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _IS_PED_DRUNK = 0x10e774ddaf0edb19;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _IS_PED_INTIMIDATED = 0x47c1d415a88864aa;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _IS_PED_IN_NAVIGABLE_WATER = 0xe6f8f3c623772f98;
        /// <summary>(Ped ped, Vector3 coords, float radius, bool p5) : bool. Name: guide.</summary>
        public const ulong _IS_PED_IN_POINT = 0xaf04ee80f87f8954;
        /// <summary>(Ped ped, bool b1) : bool. Name: guide.</summary>
        public const ulong _IS_PED_LEADING_ANY_GROUP = 0x185f1f0e6e889f30;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _IS_PED_USING_ACTION_MODE_2 = 0x518ed3fc144df729;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _IS_PED_VISIBILITY_TRACKED = 0x17786714aefdcf83;
        /// <summary>(int p0) : bool. Name: guide.</summary>
        public const ulong _IS_SCENARIO_BLOCKING_AREA_VALID = 0x144626c96e5a0634;
        /// <summary>(Ped ped, uint (hash) p1) : bool. Name: guide.</summary>
        public const ulong _PED_APPLY_SPEECH_RELATIONSHIP = 0x87b5595ce1fe8bfb;
        /// <summary>(Ped ped) : void. Name: guide.</summary>
        public const ulong _PED_CLEAR_LOCO_MOTION = 0xd45080b26ca3091b;
        /// <summary>(Ped ped, int presetName, Ped targetPed, int duration, int flag) : void. Name: guide.</summary>
        public const ulong _PED_EMOTIONAL_PRESET_LOCO_MOTION = 0xb74a8687554faf25;
        /// <summary>(Ped ped, uint (hash) p1) : void. Name: guide.</summary>
        public const ulong _PED_REMOVE_SPEECH_RELATIONSHIP = 0x21f60cb9d4b31e8f;
        /// <summary>(Ped ped, int memoryType) : void. Name: guide.</summary>
        public const ulong _PED_SET_SIMPLE_PLAYER_MEMORY = 0xcbd9917d3b6b3895;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _PED_WAS_KILLED_BY_HEADSHOT = 0xca87839bf9056b37;
        /// <summary>(uint (hash) nameHash, Ped ped) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _REMOVE_MOTION_TYPE_ASSET = 0xbb6f93202184d4be;
        /// <summary>(Ped ped, int variableName) : void. Name: guide.</summary>
        public const ulong _REMOVE_PED_BLACKBOARD_BOOL = 0xacc865cd59098413;
        /// <summary>(Ped ped, int variableName) : void. Name: guide.</summary>
        public const ulong _REMOVE_PED_BLACKBOARD_FLOAT = 0xe47fdf45beee761a;
        /// <summary>(Ped ped, int variableName) : void. Name: guide.</summary>
        public const ulong _REMOVE_PED_BLACKBOARD_HASH = 0xbdea986ff1e8c879;
        /// <summary>(Ped ped, int variableName) : void. Name: guide.</summary>
        public const ulong _REMOVE_PED_BLACKBOARD_INT = 0x587ec1987e48abd7;
        /// <summary>(Ped ped, int name) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _REMOVE_PED_EMOTIONAL_PRESET = 0xfe57daa503c454e7;
        /// <summary>(Ped ped, int volume) : bool. Name: guide.</summary>
        public const ulong _REMOVE_PED_STAY_OUT_VOLUME = 0x2d24be0af354bfb3;
        /// <summary>(Ped ped, Ped targetPed) : void. Name: guide.</summary>
        public const ulong _REMOVE_TARGET = 0xc2735c01b8f8163d;
        /// <summary>(uint (hash) nameHash, Ped ped) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _REQUEST_MOTION_TYPE_ASSET = 0x656e61fc0815daf4;
        /// <summary>(Ped ped, int name) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _REQUEST_PED_EMOTIONAL_PRESET = 0x52e66ea0a3c3aa15;
        /// <summary>(int numPeds) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _RESERVE_AMBIENT_PEDS = 0x2570fd4b126a7d4c;
        /// <summary>(int numPeds) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _RESERVE_AMBIENT_PEDS_TOTAL = 0xe01e29bb0ff71f45;
        /// <summary>(Ped ped) : void. Name: guide.</summary>
        public const ulong _RESET_PED_STAMINA = 0x38fc39f2c9aec500;
        /// <summary>(Ped ped, float stamina) : void. Name: guide.</summary>
        public const ulong _RESTORE_PED_STAMINA = 0x76405de098a97f2f;
        /// <summary>(Ped ped, float modifier) : void. Name: guide.</summary>
        public const ulong _SET_ACCURACY_AGAINST_LOCAL_PLAYER_MODIFIER = 0xe899752c3dd99559;
        /// <summary>(float multiplier) : void. Name: guide.</summary>
        public const ulong _SET_AMBIENT_PED_DENSITY_MULTIPLIER_THIS_FRAME = 0x1df591da54f2aac0;
        /// <summary>(Ped horse, float modifier) : void. Name: guide.</summary>
        public const ulong _SET_CURRENT_DEFENSE_AGAINST_PLAYERS_MODIFIER = 0x02b214f5f961220e;
        /// <summary>(Entity entity0, bool toggle) : void. Name: guide.</summary>
        public const ulong _SET_FORMATION_AUTO_ASSIGN_POSITION = 0xdfbb931db8709466;
        /// <summary>(Ped ped, float f1) : void. Name: guide.</summary>
        public const ulong _SET_HEALTH_RECHARGE_MULTIPLIER = 0x57c5eaaf21e4e6f8;
        /// <summary>(Ped ped, int p1, int boneId, Vector3 vec3, Vector3 vec4, float p9) : void. Name: guide.</summary>
        public const ulong _SET_PED_ACTIVATE_WOUND_EFFECT = 0x18e46995002ab260;
        /// <summary>(Ped ped, uint (hash) playerType) : void. Name: guide.</summary>
        public const ulong _SET_PED_ACTIVE_PLAYER_TYPE = 0x378f4d204d7a52f1;
        /// <summary>(Ped ped, int variableName, bool value, int removeTimer) : void. Name: guide.</summary>
        public const ulong _SET_PED_BLACKBOARD_BOOL = 0xe734f08a346bfe06;
        /// <summary>(Ped ped, int variableName, float value, int removeTimer) : void. Name: guide.</summary>
        public const ulong _SET_PED_BLACKBOARD_FLOAT = 0xb0141d42bc83f724;
        /// <summary>(Ped ped, int variableName, int value, int removeTimer) : void. Name: guide.</summary>
        public const ulong _SET_PED_BLACKBOARD_HASH = 0x30e9a1f2589d3629;
        /// <summary>(Ped ped, int variableName, int value, int removeTimer) : void. Name: guide.</summary>
        public const ulong _SET_PED_BLACKBOARD_INT = 0xb3c09450a0acfef3;
        /// <summary>(Ped ped, uint (hash) brawlingStyle) : void. Name: guide.</summary>
        public const ulong _SET_PED_BRAWLING_STYLE = 0xd7732a927457c33b;
        /// <summary>(Ped ped, bool toggle) : void. Name: guide.</summary>
        public const ulong _SET_PED_CAN_BE_LASSOED = 0x20881bb60296bc49;
        /// <summary>(Ped ped, uint (hash) p1) : void. Name: guide.</summary>
        public const ulong _SET_PED_COMBAT_ATTRIBUTE_HASH = 0xbe1b8da3428aaffe;
        /// <summary>(Ped ped, uint (hash) behaviour) : void. Name: guide.</summary>
        public const ulong _SET_PED_COMBAT_BEHAVIOUR = 0x8f444f566dc75c26;
        /// <summary>(Ped ped, uint (hash) combatStyleHash, int p2, float duration) : void. Name: guide.</summary>
        public const ulong _SET_PED_COMBAT_STYLE = 0x8bc575a37533faf9;
        /// <summary>(Ped ped, uint (hash) combatStyleModHash, float duration) : void. Name: guide.</summary>
        public const ulong _SET_PED_COMBAT_STYLE_MOD = 0x5917eb1574e171ca;
        /// <summary>(Ped ped, int damageCleanliness) : void. Name: guide.</summary>
        public const ulong _SET_PED_DAMAGE_CLEANLINESS = 0xfe57f85a8ad78dfe;
        /// <summary>(Ped ped, Entity entity, Vector3 coords, float radius, bool p6, bool p7) : void. Name: guide.</summary>
        public const ulong _SET_PED_DEFENSIVE_SPHERE_ATTACHED_TO_ENTITY = 0x9bf4c613e7abde83;
        /// <summary>(Ped ped, int locoMotionType) : void. Name: guide.</summary>
        public const ulong _SET_PED_DESIRED_LOCO_MOTION_TYPE = 0x13334b63760a1852;
        /// <summary>(Ped ped, bool toggle) : void. Name: guide.</summary>
        public const ulong _SET_PED_DESIRES_GROUP = 0x9985af28452d5cee;
        /// <summary>(Ped ped, bool enabled, float drunknessLevel) : void. Name: guide.</summary>
        public const ulong _SET_PED_DRUNKNESS = 0xa4fb052cbf9330aa;
        /// <summary>(Ped ped, float multiplier) : void. Name: guide.</summary>
        public const ulong _SET_PED_HEADSHOT_DAMAGE_MULTIPLIER = 0xdc4745a9d456e737;
        /// <summary>(Ped ped, uint (hash) configHash) : void. Name: guide.</summary>
        public const ulong _SET_PED_HEALTH_CONFIG = 0xfc4bc5c80947d031;
        /// <summary>(Ped ped, int flags, bool b2) : void. Name: guide.</summary>
        public const ulong _SET_PED_INCAPACITATION_FLAGS = 0x307e45b8298490c4;
        /// <summary>(Ped ped, uint (hash) personality) : void. Name: guide.</summary>
        public const ulong _SET_PED_INTERACTION_PERSONALITY = 0xf8efa055db37d109;
        /// <summary>(Ped ped, uint (hash) actionHash) : bool. Name: guide.</summary>
        public const ulong _SET_PED_MELEE_ACTION = 0xc8e38bf83b750bdf;
        /// <summary>(Ped ped, uint (hash) personality) : void. Name: guide.</summary>
        public const ulong _SET_PED_PERSONALITY = 0x52d2dbc84749bcf1;
        /// <summary>(Ped ped, int boneId, Vector3 scale) : void. Name: guide.</summary>
        public const ulong _SET_PED_RAGDOLL_BONE_SCALE = 0x703c39e53e856b33;
        /// <summary>(Ped ped, float volume) : void. Name: guide.</summary>
        public const ulong _SET_PED_VOICE_VOLUME = 0xdbd39d942fa529e0;
        /// <summary>(Ped ped, float amount) : void. Name: guide.</summary>
        public const ulong _SET_PED_WETNESS_AMOUNT = 0x8f175d3406300a44;
        /// <summary>(Ped ped, int i1, int duration) : void. Name: guide.</summary>
        public const ulong _SET_PLAYER_GREET_DISABLED_FOR_PED = 0xeac984abe6e8c3c0;
        /// <summary>(Ped ped, int p1) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _SET_REMOVE_PED_NETWORKED = 0x0aa5ad4ec65d03a5;
        /// <summary>(Ped ped) : void. Name: guide.</summary>
        public const ulong _SET_STAGED_PED_FLAG = 0x45f42d03fd7184c4;
        /// <summary>(Ped ped, float f1) : void. Name: guide.</summary>
        public const ulong _SET_STAMINA_DEPLETION_MULTIPLIER = 0x7a276db410a5c2dd;
        /// <summary>(Ped ped, float f1) : void. Name: guide.</summary>
        public const ulong _SET_STAMINA_RECHARGE_MULTIPLIER = 0xc5754b5bcba36066;
        /// <summary>(Ped ped, float totalDamage) : void. Name: guide.</summary>
        public const ulong _SET_TOTAL_PED_DAMAGE_FROM_AI = 0x46ec379f8c4906f8;
        /// <summary>(Ped ped, Vector3 coords, bool p4, float p5, int p6, float p7) : Entity. Name: guide.</summary>
        public const ulong _SHOOT_TRIGGER_AT_COORDS = 0xeaab194fb3a80d82;
        /// <summary>(Ped ped, Vector3 coords, float scale) : void. Name: guide.</summary>
        public const ulong _TOGGLE_PLAYER_PED_FLINCH = 0xd4ebcc4af61c873a;
        /// <summary>(int numPeds) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _UNRESERVE_AMBIENT_PEDS = 0x859ae38e82b18f59;
        /// <summary>(Ped ped, float value) : void. Name: guide.</summary>
        public const ulong _UPDATE_PED_WOUND_EFFECT = 0x726ee0b6994e3488;
        /// <summary>(Ped ped) : void. Name: guide.</summary>
        public const ulong _WARP_PED_OUT_OF_VEHICLE = 0x44c88ed01f49e127;
    }
    public static class PERSCHAR
    {
        /// <summary>(Entity persChar) : int. Name: verified-descriptive.</summary>
        public const ulong VI_GET_PERSCHAR_CHARACTER_HASH = 0xe14d40f7f7b2b95d;
        /// <summary>(uint (hash) characterHash) : Entity. Name: verified-descriptive. Needs a script thread: refused.</summary>
        public const ulong VI_GET_PERSISTENT_CHARACTER = 0xcff4391aeed220a9;
        /// <summary>(uint (hash) hash) : Entity. Name: guide.</summary>
        public const ulong _CREATE_PERSISTENT_CHARACTER = 0x9a7c26aeb0891c98;
        /// <summary>(Entity persChar) : void. Name: guide.</summary>
        public const ulong _DELETE_PERSCHAR = 0xb2a0083f03883a4b;
        /// <summary>(Entity persChar) : void. Name: guide.</summary>
        public const ulong _FORCE_DESPAWN_PERSCHAR = 0x093c2d7884dfb077;
        /// <summary>(Entity persChar) : Entity. Name: guide.</summary>
        public const ulong _FORCE_SPAWN_PERSCHAR = 0x88668b8df3523c56;
        /// <summary>(Ped ped) : Entity. Name: guide.</summary>
        public const ulong _GET_PERSCHAR_INDEX_FROM_PED_INDEX = 0xc2afef69cd5e1c47;
        /// <summary>(uint (hash) persCharHash) : uint (hash). Name: guide.</summary>
        public const ulong _GET_PERSCHAR_MODEL_NAME = 0x39fe8c2e5ff208f9;
        /// <summary>(uint (hash) persCharHash) : uint (hash). Name: guide.</summary>
        public const ulong _GET_PERSCHAR_OUTFIT = 0x8213fcac2369aa2b;
        /// <summary>(Entity persChar) : Ped. Name: guide.</summary>
        public const ulong _GET_PERSCHAR_PED_INDEX = 0x9351e011ce38f58e;
        /// <summary>(Entity persChar) : bool. Name: guide.</summary>
        public const ulong _IS_PERSISTENT_CHARACTER_DEAD = 0x59f8bd2814674c73;
        /// <summary>(Entity persChar) : bool. Name: guide.</summary>
        public const ulong _IS_PERSISTENT_CHARACTER_VALID = 0x6eccaa0c7ff20c03;
        /// <summary>(uint (hash) persCharHash) : void. Name: guide.</summary>
        public const ulong _RESET_PERSCHAR_SCHEDULE = 0x6d32bf9374bbd8c5;
        /// <summary>(Entity persChar) : void. Name: guide.</summary>
        public const ulong _RETASK_PERSISTENT_CHARACTER = 0x8023fce99ce32d28;
        /// <summary>(Entity persChar) : bool. Name: guide.</summary>
        public const ulong _REVIVE_PERSCHAR = 0x687eadeab6573d32;
        /// <summary>(uint (hash) persCharHash, uint (hash) outfit) : void. Name: guide.</summary>
        public const ulong _SET_PERSCHAR_OUTFIT = 0x12e2f421d207632d;
        /// <summary>(uint (hash) persCharHash, int schedule) : void. Name: guide.</summary>
        public const ulong _SET_PERSCHAR_SCHEDULE = 0x513a2986e7829a0c;
    }
    public static class PHYSICS
    {
        /// <summary>(Entity entity) : void. Name: corroborated.</summary>
        public const ulong ACTIVATE_PHYSICS = 0x0f1df8cf8efcee52;
        /// <summary>(Entity entity, Vector3 vec1, float p1, Vector3 vec3, float p8, int p9, bool p10) : void. Name: corroborated.</summary>
        public const ulong BREAK_ENTITY_GLASS = 0x091cf70cd19b72e9;
        /// <summary>(Entity entity) : Vector3. Name: corroborated.</summary>
        public const ulong GET_CGOFFSET = 0x585cc9ed7deb5b4a;
        /// <summary>(Object object, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_DISABLE_BREAKING = 0x9df182a4a313e57b;
        /// <summary>(Object object, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_DISABLE_FRAG_DAMAGE = 0xde3e9304fe45c512;
    }
    public static class PLAYER
    {
        /// <summary>(Ped player) : void. Name: verified-medium.</summary>
        public const ulong CLEAR_PLAYER_WANTED_LEVEL = 0x6d738559b1b46693;
        /// <summary>(long player, bool toggle) : void. Name: corroborated.</summary>
        public const ulong DISABLE_PLAYER_FIRING = 0x2a060376d68f6d60;
        /// <summary>(Entity entity, out hash type) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_DISCOVERABLE_NAME_HASH_AND_TYPE_FOR_ENTITY = 0xc4007492fec69c85;
        /// <summary>(int i0, struct entity) : bool. Name: corroborated.</summary>
        public const ulong GET_ENTITY_PLAYER_IS_FREE_AIMING_AT = 0xf47cf152597e83ee;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_MAX_WANTED_LEVEL = 0x1d4867b52fb3052e;
        /// <summary>() : Vehicle. Name: verified-medium.</summary>
        public const ulong GET_PLAYERS_LAST_VEHICLE = 0xf4f4e615d069188d;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_PLAYER_INDEX = 0x26a8372bb81c7a4f;
        /// <summary>(int i0, struct outEntity, bool p2, bool p3) : bool. Name: corroborated.</summary>
        public const ulong GET_PLAYER_INTERACTION_TARGET_ENTITY = 0x3cd0db1ec11e0857;
        /// <summary>(int i0) : Ped. Name: corroborated.</summary>
        public const ulong GET_PLAYER_PED = 0x2dfe46c8d8a0daa1;
        /// <summary>(int i0, struct entity) : bool. Name: corroborated.</summary>
        public const ulong GET_PLAYER_TARGET_ENTITY = 0x6637598f5199c222;
        /// <summary>(Ped player) : int. Name: verified-medium.</summary>
        public const ulong GET_PLAYER_WANTED_LEVEL = 0xf6740262543acd06;
        /// <summary>(int wantedLevel) : int. Name: corroborated.</summary>
        public const ulong GET_WANTED_LEVEL_THRESHOLD = 0x708270f8e4e5c4ca;
        /// <summary>(Ped player, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong GIVE_PLAYER_RAGDOLL_CONTROL = 0xc10b2518dedec47c;
        /// <summary>(Ped player, bool atArresting) : bool. Name: guide-order-conflict.</summary>
        public const ulong IS_PLAYER_BEING_ARRESTED = 0x9c3a7c8b37e7c516;
        /// <summary>() : bool. Name: inferred-medium.</summary>
        public const ulong IS_PLAYER_BEING_ARRESTED_C7F3 = 0xc7f3eaefab7558ed;
        /// <summary>(int i0) : bool. Name: corroborated.</summary>
        public const ulong IS_PLAYER_DEAD = 0x98670c68d163c034;
        /// <summary>(int i0) : bool. Name: corroborated.</summary>
        public const ulong IS_PLAYER_FREE_AIMING = 0xb41e31626c906982;
        /// <summary>(int i0, Entity entity) : bool. Name: corroborated.</summary>
        public const ulong IS_PLAYER_FREE_AIMING_AT_ENTITY = 0x978ec2da73983ee3;
        /// <summary>() : bool. Name: inferred-medium.</summary>
        public const ulong IS_PLAYER_ONLINE = 0xbd224f14acbc17c1;
        /// <summary>(int i0) : bool. Name: corroborated.</summary>
        public const ulong IS_PLAYER_PLAYING = 0x93551a734004ca67;
        /// <summary>(int i0) : bool. Name: corroborated.</summary>
        public const ulong IS_PLAYER_TARGETTING_ANYTHING = 0xf06ca07cb9fa3991;
        /// <summary>(int i0, Entity entity, bool p2) : bool. Name: corroborated.</summary>
        public const ulong IS_PLAYER_TARGETTING_ENTITY = 0xe9977585d8076023;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_PLAYER_TELEPORT_ACTIVE = 0x787c014af7a11514;
        /// <summary>(Ped player, int wantedLevel) : bool. Name: corroborated.</summary>
        public const ulong IS_PLAYER_WANTED_LEVEL_GREATER = 0xdbcdb3c91e3f52b3;
        /// <summary>(Ped player, int p1) : bool. Name: corroborated.</summary>
        public const ulong IS_SPECIAL_ABILITY_ACTIVE = 0x82569a0f4e9ddc34;
        /// <summary>(Ped player, int p1) : bool. Name: corroborated.</summary>
        public const ulong IS_SPECIAL_ABILITY_ENABLED = 0xa062b76b21937a68;
        /// <summary>() : Ped. Name: verified-medium.</summary>
        public const ulong PLAYER_PED_ID = 0x6471f11ff69d8a77;
        /// <summary>() : void. Name: inferred-medium.</summary>
        public const ulong REMOVE_SCRIPT_FIRE_POSITION = 0x35decf1a3b15507b;
        /// <summary>(int wantedLvlThresh) : void. Name: corroborated.</summary>
        public const ulong REPORT_CRIME = 0xf787567009fc7988;
        /// <summary>(Ped player, int i1) : void. Name: corroborated.</summary>
        public const ulong REPORT_POLICE_SPOTTED_PLAYER = 0x05963394343308c0;
        /// <summary>(Ped player) : void. Name: corroborated.</summary>
        public const ulong RESET_PLAYER_ARREST_STATE = 0x3ce0e8afed6e86ce;
        /// <summary>(int i0) : void. Name: corroborated.</summary>
        public const ulong RESET_PLAYER_INPUT_GAIT = 0x4d8b7d649e5d1135;
        /// <summary>(Ped player) : void. Name: corroborated.</summary>
        public const ulong RESET_WANTED_LEVEL_DIFFICULTY = 0x7174f351f9d2eb0e;
        /// <summary>(int i0, float multiplier) : void. Name: corroborated.</summary>
        public const ulong SET_AIR_DRAG_MULTIPLIER_FOR_PLAYERS_VEHICLE = 0x17b625e9a259aff0;
        /// <summary>(Ped player) : void. Name: corroborated.</summary>
        public const ulong SET_ALL_NEUTRAL_RANDOM_PEDS_FLEE_THIS_FRAME = 0x8192c08de98ad255;
        /// <summary>(Ped player) : void. Name: corroborated.</summary>
        public const ulong SET_ALL_RANDOM_PEDS_FLEE_THIS_FRAME = 0xd0e214f52a3e6759;
        /// <summary>(Ped player, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_DISABLE_AMBIENT_MELEE_MOVE = 0xe34ddddeb5dce9f9;
        /// <summary>(Ped player, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_EVERYONE_IGNORE_PLAYER = 0x76da47adcb9cf589;
        /// <summary>(int maxWantedLevel) : void. Name: verified-high.</summary>
        public const ulong SET_MAX_WANTED_LEVEL = 0x11dc91e6d75b42d3;
        /// <summary>(int i0, bool toggle, Ped ped, int p3, bool b4, bool p4) : void. Name: corroborated.</summary>
        public const ulong SET_PLAYER_FORCED_AIM = 0x514d02f02a033e99;
        /// <summary>(int i0, float regenRate) : void. Name: corroborated.</summary>
        public const ulong SET_PLAYER_HEALTH_RECHARGE_MULTIPLIER = 0x14308f2177663dbb;
        /// <summary>(int i0, uint (hash) modelHash, bool p2) : void. Name: corroborated.</summary>
        public const ulong SET_PLAYER_MODEL = 0x895ceaf912bfc7ff;
        /// <summary>(int i0, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_PLAYER_SIMULATE_AIMING = 0x7e33202d1fbb8210;
        /// <summary>(int targetMode, bool b1) : void. Name: corroborated.</summary>
        public const ulong SET_PLAYER_TARGETING_MODE = 0xbfe18cfd29956be0;
        /// <summary>(Ped player, bool toggle) : void. Name: inferred-high.</summary>
        public const ulong SET_POLICE_IGNORE_PLAYER = 0x3cdc5451252f7504;
        /// <summary>(Ped player, float difficulty) : void. Name: inferred-medium.</summary>
        public const ulong SET_WANTED_LEVEL_DIFFICULTY = 0x6a7eca88bd1256ce;
        /// <summary>(int i0, float speed, int duration, float heading, bool p4, bool p5) : void. Name: corroborated.</summary>
        public const ulong SIMULATE_PLAYER_INPUT_GAIT = 0xbdd3bcaa05f3f9c3;
        /// <summary>(int i0, Vector3 coords, float heading, bool b3, bool b4, bool p5, bool p6, bool p7, bool p8) : void. Name: corroborated.</summary>
        public const ulong START_PLAYER_TELEPORT = 0xa12259a42077dd3a;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong STOP_PLAYER_TELEPORT = 0xb99fe417f7a7479e;
        /// <summary>(Ped player, uint (hash) crimeType, int p2, int p3, int p4) : void. Name: corroborated.</summary>
        public const ulong SUPPRESS_CRIME_THIS_FRAME = 0x2a828c7687ae881b;
        /// <summary>(int i0, bool b1) : bool. Name: corroborated.</summary>
        public const ulong UPDATE_PLAYER_TELEPORT = 0x8d34043e3c6231b9;
        /// <summary>(Ped ped, int abilityType, float amount, bool flagA, bool flagB) : void. Name: inferred-medium.</summary>
        public const ulong VI_CHARGE_SPECIAL_ABILITY = 0x8c63a2329e25363c;
        /// <summary>(Ped ped, int abilityType, int part) : void. Name: inferred-medium.</summary>
        public const ulong VI_FILL_PLAYER_SPECIAL_ABILITY_PART = 0xfbaec2554bc03245;
        /// <summary>() : Entity. Name: verified-descriptive.</summary>
        public const ulong VI_GET_PLAYERS_LAST_VEHICLE_B = 0x4696a1e656b0c1f5;
        /// <summary>(int playerIndex) : int. Name: verified-descriptive.</summary>
        public const ulong VI_GET_PLAYER_CHARACTER_HASH = 0x6bb683fc651cce47;
        /// <summary>(Ped ped, int abilityType) : float. Name: inferred-medium.</summary>
        public const ulong VI_GET_PLAYER_SPECIAL_ABILITY_AMOUNT = 0xcb46515410d66217;
        /// <summary>() : Entity. Name: verified-descriptive.</summary>
        public const ulong VI_GET_SECONDARY_PLAYER_PED = 0xda47d31e9be29968;
        /// <summary>(Ped player, int level) : void. Name: inferred-medium.</summary>
        public const ulong VI_RAISE_PLAYER_WANTED_LEVEL = 0x88c97e5e37d82c5f;
        /// <summary>(Ped ped, int abilityType) : void. Name: inferred-medium.</summary>
        public const ulong VI_RESET_PLAYER_SPECIAL_ABILITY = 0x5c6f8422c801ae63;
        /// <summary>(int i0, int name) : void. Name: guide.</summary>
        public const ulong _DISABLE_PLAYER_INTERACTIVE_FOCUS_PRESET = 0xbda0ee0e3985b6ef;
        /// <summary>(uint (hash) p0, int model, uint (hash) hash2) : uint (hash). Name: guide.</summary>
        public const ulong _GET_CONSTRUCTED_DISCOVERED_CHARACTER_NAME = 0xdc3e99dc717bee65;
        /// <summary>(int i0, int p1, uint (hash) discoveryHash) : bool. Name: guide.</summary>
        public const ulong _GET_HAS_PLAYER_DISCOVERED_CHARACTER_NAME_SP = 0x84f88e65f88d0782;
        /// <summary>(int i0, struct entity) : bool. Name: guide.</summary>
        public const ulong _GET_PLAYER_FREE_AIM_CLOSEST_ENTITY = 0x13eb5e998516c3ba;
        /// <summary>(int i0) : bool. Name: guide.</summary>
        public const ulong _IS_PLAYER_FREE_FOCUSING = 0xf8f71b7de5ae4019;
        /// <summary>(Ped player, int i1, bool toggle) : void. Name: guide.</summary>
        public const ulong _MODIFY_INFINITE_TRAIL_VISION = 0x4fa3c27cd75ec409;
        /// <summary>(int i0, uint (hash) promptType, int promptMode, bool disabled) : void. Name: guide.</summary>
        public const ulong _MODIFY_PLAYER_UI_PROMPT = 0x0f91be31f8ae2b9e;
        /// <summary>(int i0, Ped ped, uint (hash) promptType, int promptMode, bool enabled) : void. Name: guide.</summary>
        public const ulong _MODIFY_PLAYER_UI_PROMPT_FOR_PED = 0x0658b9ca5c24c812;
        /// <summary>(int i0, float modifier) : void. Name: guide.</summary>
        public const ulong _SET_AI_PLAYER_DEFENSE_MODIFIER_AGAINST_AI = 0x6c50d96d6ebf8e00;
        /// <summary>(Ped player, bool disable) : void. Name: guide.</summary>
        public const ulong _SET_DISABLE_PLAYER_WANTED_LEVEL = 0xc6e004e4798b2ec7;
        /// <summary>(int maxWantedLevel) : void. Name: guide.</summary>
        public const ulong _SET_MAX_WANTED_LEVEL_2 = 0xea51341d15921f32;
        /// <summary>(int i0, bool enable) : void. Name: guide.</summary>
        public const ulong _SET_PLAYER_CAN_PICKUP_HAT = 0x109f8e3b535ba223;
        /// <summary>(Ped player, int i1, uint (hash) auraHash) : void. Name: guide.</summary>
        public const ulong _SET_PLAYER_DEAD_EYE_AURA_BY_HASH = 0xd7a5b49889717e51;
        /// <summary>(int i0, int type, float defenseModifier) : void. Name: guide.</summary>
        public const ulong _SET_PLAYER_DEFENSE_TYPE_MODIFIER = 0x1ac032fa6c0b6635;
        /// <summary>(int i0, int p1, uint (hash) discoveryHash, bool b3, bool b4) : void. Name: guide.</summary>
        public const ulong _SET_PLAYER_HAS_DISCOVERED_CHARACTER_NAME_SP = 0x920468bd6b92b932;
        /// <summary>(int i0, float accuracy) : void. Name: guide.</summary>
        public const ulong _SET_PLAYER_LOCAL_ACCURACY_FLOOR_MODIFIER = 0x04319582b1596e77;
        /// <summary>(int i0, bool showingInfoCard) : void. Name: guide.</summary>
        public const ulong _SET_SHOW_INFO_CARD = 0x4c0c8fdc23977d64;
        /// <summary>(Ped player, int i1, int type) : void. Name: guide.</summary>
        public const ulong _SET_SPECIAL_ABILITY_TYPE = 0x5fa523dcff45ccc2;
        /// <summary>(Ped player, int i1) : void. Name: guide.</summary>
        public const ulong _SPECIAL_ABILITY_SET_ACTIVATE = 0xd4ea5753445ebff9;
        /// <summary>(Ped player, int i1, bool disabled) : void. Name: guide.</summary>
        public const ulong _SPECIAL_ABILITY_SET_DISABLED = 0x10fe878a519c8447;
    }
    public static class POPULATION
    {
        /// <summary>(bool b0, bool unk) : void. Name: corroborated.</summary>
        public const ulong DISABLE_AMBIENT_ROAD_POPULATION = 0x577da37a39233d5c;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong ENABLE_AMBIENT_ROAD_POPULATION = 0x1add715e436f420b;
        /// <summary>(uint (hash) popSetHash) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_NUM_MODELS_IN_POPULATION_SET = 0x2f1b8a9b5e1ce8e1;
        /// <summary>(uint (hash) popSetHash, int index) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_PED_MODEL_NAME_IN_POPULATION_SET = 0xcc48ec61c1505e3a;
        /// <summary>(int volume, uint (hash) includeFlags, int excludeFlags, uint (hash) p3, uint (hash) p4, uint (hash) p5, int p6, bool b7) : void. Name: guide.</summary>
        public const ulong _ADD_AMBIENT_AVOIDANCE_RESTRICTION = 0x6b1bd1794a92be59;
        /// <summary>(int volume) : void. Name: guide.</summary>
        public const ulong _REMOVE_AMBIENT_AVOIDANCE_RESTRICTION = 0xf4d6befd8b3d4c23;
        /// <summary>(Ped ped, int p1) : void. Name: guide.</summary>
        public const ulong _SET_PED_SHOULD_IGNORE_AVOIDANCE_VOLUMES = 0xbfe6d77b08b1ecb0;
    }
    public static class PROPSET
    {
        /// <summary>(Vehicle vehicle, uint (hash) propset) : void. Name: guide.</summary>
        public const ulong _ADD_PROP_SET_FOR_VEHICLE = 0x65d1a91527f0506e;
        /// <summary>(Entity propSet, bool p1, bool p2) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _DELETE_PROP_SET = 0xaa26284ba753e8c5;
        /// <summary>(Entity propSet, int itemSet, uint (hash) model, bool p3, bool p4) : int. Name: guide.</summary>
        public const ulong _GET_ENTITIES_FROM_PROP_SET = 0x9f01f96a8c7d8e49;
        /// <summary>(Vehicle vehicle, int i1) : Entity. Name: guide.</summary>
        public const ulong _GET_VEHICLE_PROP_SET = 0x9fd7fc1a31d53290;
        /// <summary>(uint (hash) hash) : bool. Name: guide.</summary>
        public const ulong _HAS_PROP_SET_LOADED_2 = 0xb29582692f6f5410;
        /// <summary>(uint (hash) hash) : bool. Name: guide.</summary>
        public const ulong _REQUEST_PROP_SET_2 = 0xa70c535418d0a6e6;
    }
    public static class SCRIPT
    {
        /// <summary>(int scriptName) : bool. Name: inferred-high.</summary>
        public const ulong DOES_SCRIPT_EXIST = 0xa30f4c78c1697e9d;
        /// <summary>(uint (hash) scriptHash) : bool. Name: corroborated.</summary>
        public const ulong DOES_SCRIPT_WITH_NAME_HASH_EXIST = 0x609d7d7b5cb1768b;
        /// <summary>() : uint (hash). Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong GET_HASH_OF_THIS_SCRIPT_NAME = 0xa3d9b69f43d36d80;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong GET_ID_OF_THIS_THREAD = 0x9410969faaada3cb;
        /// <summary>(int threadId, bool ignoreKilledState) : bool. Name: corroborated.</summary>
        public const ulong IS_THREAD_ACTIVE = 0x27059be8b91651c9;
        /// <summary>() : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong IS_THREAD_EXIT_REQUESTED = 0x1cf8044161b109ea;
        /// <summary>() : int. Name: corroborated.</summary>
        public const ulong SCRIPT_THREAD_ITERATOR_GET_NEXT_THREAD_ID = 0x817c8283c31c04e9;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong SCRIPT_THREAD_ITERATOR_RESET = 0x232797b2c6c7d147;
        /// <summary>(bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_NO_LOADING_SCREEN = 0x55fc706aa347cea9;
        /// <summary>(uint (hash) scriptHash) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong SET_SCRIPT_WITH_NAME_HASH_AS_NO_LONGER_NEEDED = 0x9837c9e1af8dc5ea;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong SHUTDOWN_LOADING_SCREEN = 0x7779252003e86281;
        /// <summary>(int threadId) : void. Name: corroborated.</summary>
        public const ulong TERMINATE_THREAD = 0xbf15e5ad7812ad51;
        /// <summary>(int area) : Vector3. Name: verified-descriptive.</summary>
        public const ulong VI_GET_AREA_COORDS = 0xf77f6f37ab9b41ba;
        /// <summary>(int nameHash) : int. Name: verified-descriptive. Needs a script thread: refused.</summary>
        public const ulong VI_GET_SCRIPT_AREA_BY_NAME = 0x2c024b662d58a645;
        /// <summary>(uint (hash) nameHash) : long. Name: verified-descriptive. Needs a script thread: refused.</summary>
        public const ulong VI_GET_SCRIPT_ARRAY_BY_NAME = 0x131bb29dfa1db33c;
        /// <summary>(uint (hash) nameHash, int index) : int. Name: verified-descriptive. Needs a script thread: refused.</summary>
        public const ulong VI_GET_SCRIPT_ARRAY_ELEMENT_BY_NAME = 0xa74f3e653f07cf97;
        /// <summary>(uint (hash) nameHash) : int. Name: verified-descriptive. Needs a script thread: refused.</summary>
        public const ulong VI_GET_SCRIPT_ARRAY_LENGTH_BY_NAME = 0xd7871df8f0309f1a;
        /// <summary>(uint (hash) nameHash) : Entity. Name: verified-descriptive. Needs a script thread: refused.</summary>
        public const ulong VI_GET_SCRIPT_ENTITY_BY_NAME = 0x35ac71f2b30d834b;
        /// <summary>(uint (hash) nameHash) : int. Name: verified-descriptive. Needs a script thread: refused.</summary>
        public const ulong VI_GET_SCRIPT_INDEX_BY_NAME = 0x56681708268ee031;
        /// <summary>(uint (hash) nameHash) : Entity. Name: verified-descriptive. Needs a script thread: refused.</summary>
        public const ulong VI_GET_SCRIPT_PERSCHAR_BY_NAME = 0x3a50de2ea1caa9dd;
        /// <summary>(uint (hash) nameHash) : Entity. Name: verified-descriptive. Needs a script thread: refused.</summary>
        public const ulong VI_GET_SCRIPT_PROP_BY_NAME = 0x50b831d1e99f53a5;
        /// <summary>(uint (hash) nameHash) : Entity. Name: verified-descriptive. Needs a script thread: refused.</summary>
        public const ulong VI_GET_SCRIPT_VEHICLE_BY_NAME = 0xeb4fcc8e8a932c82;
        /// <summary>(int area, Vector3 coords) : bool. Name: verified-descriptive.</summary>
        public const ulong VI_IS_POINT_IN_AREA = 0x0ec7d28323e8ff56;
        /// <summary>(uint (hash) nameHash, Entity ped) : bool. Name: inferred-high. Needs a script thread: refused.</summary>
        public const ulong VI_SET_SCRIPT_ENTITY_BY_NAME = 0x9c8b8128c3fa0054;
        /// <summary>(uint (hash) nameHash, Entity prop) : bool. Name: inferred-high. Needs a script thread: refused.</summary>
        public const ulong VI_SET_SCRIPT_PROP_BY_NAME = 0x81a8462ce17bb2c0;
        /// <summary>(uint (hash) nameHash, Entity vehicle) : bool. Name: inferred-high. Needs a script thread: refused.</summary>
        public const ulong VI_SET_SCRIPT_VEHICLE_BY_NAME = 0x926d3ff8c25a2a61;
        /// <summary>(int threadId) : uint (hash). Name: guide.</summary>
        public const ulong _GET_HASH_OF_THREAD = 0xca4d7c2f8db34762;
        /// <summary>(int threadId) : void. Name: guide.</summary>
        public const ulong _REQUEST_THREAD_EXIT = 0xa8529b93821b9bce;
    }
    public static class SHAPETEST
    {
        /// <summary>(int shapeTestHandle, out bool hit, out Vector3 endCoords, out Vector3 surfaceNormal, struct entityHit, bool b5) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_SHAPE_TEST_RESULT = 0xaef704e212175383;
        /// <summary>(Vector3 vec0, Vector3 vec1, int flags, Entity entity, int p8) : int. Name: corroborated.</summary>
        public const ulong START_EXPENSIVE_SYNCHRONOUS_SHAPE_TEST_LOS_PROBE = 0x5ce1aa79c886f927;
        /// <summary>(Vector3 pos, Vector3 dimensions, Vector3 rot, int rotationOrder, int flags, Entity entityToIgnore, int options) : int. Name: corroborated.</summary>
        public const ulong START_SHAPE_TEST_BOX = 0x3bbfe2e701b99e9d;
        /// <summary>(Vector3 vec0, Vector3 vec1, float radius, int flags, Entity entity, int p9) : int. Name: corroborated.</summary>
        public const ulong START_SHAPE_TEST_CAPSULE = 0x7075537fd7a862e4;
        /// <summary>(Vector3 vec0, Vector3 vec1, int flags, Entity entity, int p8) : int. Name: corroborated.</summary>
        public const ulong START_SHAPE_TEST_LOS_PROBE = 0xc22b06f181160a27;
        /// <summary>(Vector3 vec0, Vector3 vec1, float radius, int flags, Entity entity, int p9) : int. Name: corroborated.</summary>
        public const ulong START_SHAPE_TEST_SWEPT_SPHERE = 0xf608cdcf55a4837c;
    }
    public static class STATS
    {
        /// <summary>(uint (hash) chalHash, uint (hash) goalHash) : bool. Name: corroborated.</summary>
        public const ulong CHAL_IS_GOAL_ACTIVE = 0x68691478fb253c6d;
        /// <summary>(uint (hash) missionHash, uint (hash) goalHash) : bool. Name: inferred-medium.</summary>
        public const ulong CHAL_MISSION_IS_GOAL_COMPLETE = 0x964f8e147088502a;
        /// <summary>(struct statId, out bool value) : bool. Name: corroborated.</summary>
        public const ulong STAT_ID_GET_BOOL = 0x518c0b70ee4a192d;
        /// <summary>(struct statId, struct date, int i2) : bool. Name: inferred-medium.</summary>
        public const ulong STAT_ID_GET_DATE = 0x870f945df6893c47;
        /// <summary>(struct statId, out Vector3 value) : bool. Name: corroborated.</summary>
        public const ulong STAT_ID_GET_FLOAT = 0x63953ab228519363;
        /// <summary>(struct statId, out int p1) : bool. Name: corroborated.</summary>
        public const ulong STAT_ID_GET_INT = 0x37fd10c1898043d5;
        /// <summary>(struct statId) : bool. Name: corroborated.</summary>
        public const ulong STAT_ID_IS_VALID = 0xe368bc003b701e68;
        /// <summary>(bool value, bool p2) : bool. Name: corroborated.</summary>
        public const ulong STAT_ID_SET_BOOL = 0xcd98285ec4aef8ca;
        /// <summary>(struct statId, float value) : bool. Name: corroborated.</summary>
        public const ulong STAT_ID_SET_FLOAT = 0xef3a1097b7e42095;
        /// <summary>(struct statId, int value) : bool. Name: corroborated.</summary>
        public const ulong STAT_ID_SET_INT = 0x6a19a1115b220a20;
        /// <summary>() : bool. Name: inferred-medium.</summary>
        public const ulong STAT_IS_PLAYER_VEHICLE_ABOVE_OCEAN = 0xa9d50fc8edc2d109;
        /// <summary>(struct statId, float value) : void. Name: guide.</summary>
        public const ulong _STAT_ID_INCREMENT_FLOAT = 0x5c29f6c6b5b81c71;
        /// <summary>(struct statId, int value) : void. Name: guide.</summary>
        public const ulong _STAT_ID_INCREMENT_INT = 0xfb320da195fe7b16;
    }
    public static class STREAMING
    {
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong CLEAR_FOCUS = 0x1b6c104179335083;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong CLEAR_HD_AREA = 0xb1ad8d7227c4ddbc;
        /// <summary>(int animDict) : bool. Name: corroborated.</summary>
        public const ulong DOES_ANIM_DICT_EXIST = 0xf280eaf2ac80bb34;
        /// <summary>() : uint (hash). Name: inferred-medium.</summary>
        public const ulong GET_NUMBER_OF_STREAMING_REQUESTS = 0x5e5f5d677af55278;
        /// <summary>(int animDict) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong HAS_ANIM_DICT_LOADED = 0xff64bf35d8009017;
        /// <summary>(int animSet) : bool. Name: inferred-medium. Needs a script thread: refused.</summary>
        public const ulong HAS_ANIM_SET_LOADED = 0xaa54b6477a470fba;
        /// <summary>(int clipSet) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong HAS_CLIP_SET_LOADED = 0x25e33c4de0dc2949;
        /// <summary>(uint (hash) model, Ped ped1) : bool. Name: inferred-medium.</summary>
        public const ulong HAS_COLLISION_FOR_MODEL_LOADED = 0xaf22f749c8dec91c;
        /// <summary>(uint (hash) model) : bool. Name: corroborated.</summary>
        public const ulong HAS_MODEL_LOADED = 0x622a2e49ed7c4747;
        /// <summary>(uint (hash) fxNameHash) : bool. Name: corroborated.</summary>
        public const ulong HAS_NAMED_PTFX_ASSET_LOADED = 0x6ec70a299a448d0d;
        /// <summary>() : bool. Name: inferred-medium.</summary>
        public const ulong IPL_GROUP_SWAP_IS_ACTIVE = 0x0f62045b14d3b3b1;
        /// <summary>(struct ref0) : bool. Name: guide-order-conflict.</summary>
        public const ulong IS_IPL_ACTIVE_HASH = 0xef42c48328864646;
        /// <summary>() : bool. Name: guide-order-conflict.</summary>
        public const ulong IS_LOAD_SCENE_ACTIVE = 0x3888a0d530ba20af;
        /// <summary>() : bool. Name: guide-order-conflict.</summary>
        public const ulong IS_LOAD_SCENE_LOADED = 0xa3f8f868f6f608e4;
        /// <summary>(uint (hash) model) : bool. Name: corroborated.</summary>
        public const ulong IS_MODEL_A_PED = 0x292e82253c0f6216;
        /// <summary>(uint (hash) model) : bool. Name: corroborated.</summary>
        public const ulong IS_MODEL_A_VEHICLE = 0xd21824f5cab09d98;
        /// <summary>(uint (hash) model) : bool. Name: corroborated.</summary>
        public const ulong IS_MODEL_IN_CDIMAGE = 0x8e930071290c4928;
        /// <summary>(uint (hash) model) : bool. Name: corroborated.</summary>
        public const ulong IS_MODEL_VALID = 0xf848f103c6d37271;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong IS_PLAYER_SWITCH_IN_PROGRESS = 0xad6886e212df34e0;
        /// <summary>(Vector3 pos, Vector3 offset, float radius, int p7) : bool. Name: inferred-medium.</summary>
        public const ulong NEW_LOAD_SCENE_START = 0x1c49648fc78528b6;
        /// <summary>(Vector3 coords, float radius, int p4) : bool. Name: inferred-high.</summary>
        public const ulong NEW_LOAD_SCENE_START_SPHERE = 0x40d0e830aec0755a;
        /// <summary>() : void. Name: inferred-high.</summary>
        public const ulong NEW_LOAD_SCENE_STOP = 0x63c1863ca574fee6;
        /// <summary>(int animDict) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REMOVE_ANIM_DICT = 0xac5cc2b9b89cebaf;
        /// <summary>(int animSet) : void. Name: inferred-medium. Needs a script thread: refused.</summary>
        public const ulong REMOVE_ANIM_SET = 0x8fbdcb9f60cb7219;
        /// <summary>(int clipSet) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REMOVE_CLIP_SET = 0x1183290f7e805e4e;
        /// <summary>(string iplName) : void. Name: inferred-medium.</summary>
        public const ulong REMOVE_IPL = 0x4bfeb469a5c1a308;
        /// <summary>(uint (hash) fxNameHash) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REMOVE_NAMED_PTFX_ASSET = 0x61e37e5d0df7997d;
        /// <summary>(Vector3 coords) : void. Name: corroborated.</summary>
        public const ulong REQUEST_ADDITIONAL_COLLISION_AT_COORD = 0xaf2e76b07c5728e9;
        /// <summary>(int animDict) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REQUEST_ANIM_DICT = 0xcde06b4b579d5d52;
        /// <summary>(int clipSet) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REQUEST_CLIP_SET = 0x857dfed91089ee4a;
        /// <summary>(Vector3 coords) : void. Name: corroborated.</summary>
        public const ulong REQUEST_COLLISION_AT_COORD = 0x9d5fcc36f5c8df0e;
        /// <summary>(uint (hash) model) : void. Name: inferred-medium. Needs a script thread: refused.</summary>
        public const ulong REQUEST_COLLISION_FOR_MODEL = 0x8c866061fc2240d2;
        /// <summary>(uint (hash) iplHash) : void. Name: guide-order-conflict.</summary>
        public const ulong REQUEST_IPL_HASH = 0x85651925a68983a5;
        /// <summary>(uint (hash) model, bool p1) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REQUEST_MODEL = 0x9db903cf05d701c5;
        /// <summary>(uint (hash) fxNameHash) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REQUEST_NAMED_PTFX_ASSET = 0x43f2b1700d4dcac4;
        /// <summary>(Entity entity) : void. Name: corroborated.</summary>
        public const ulong SET_FOCUS_ENTITY = 0x70b42cf66aa5122a;
        /// <summary>(Vector3 coords, Vector3 offset) : void. Name: corroborated.</summary>
        public const ulong SET_FOCUS_POS_AND_VEL = 0x99babf1dda091077;
        /// <summary>(Vector3 coords, float radius) : void. Name: corroborated.</summary>
        public const ulong SET_HD_AREA = 0x05ca34b247746fa5;
        /// <summary>(uint (hash) model) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong SET_MODEL_AS_NO_LONGER_NEEDED = 0xd742b065b5269106;
        /// <summary>(Vector3 cameraCoord, Vector3 camRotation, float camFov, float camFarClip, int rotationOrder) : void. Name: inferred-medium.</summary>
        public const ulong SET_PLAYER_SWITCH_OUTRO = 0xc13aa2ad9e8b21b2;
        /// <summary>(uint (hash) scenarioType, bool p1) : bool. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _HAS_SCENARIO_TYPE_LOADED = 0xd1bf6b5b6bd836b2;
        /// <summary>(uint (hash) model) : bool. Name: guide.</summary>
        public const ulong _IS_MODEL_AN_OBJECT = 0xf3059961d8b11e46;
        /// <summary>(uint (hash) scenarioType) : bool. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _REMOVE_SCENARIO_ASSET = 0x35a5067ab1222616;
    }
    public static class SYSTEM
    {
        /// <summary>(int priority) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong SET_THIS_THREAD_PRIORITY = 0x0d120d5ebd49a211;
        /// <summary>(uint (hash) scriptHash, struct ref1, int stackSize, long any3) : uint (hash). Name: corroborated.</summary>
        public const ulong START_NEW_SCRIPT_WITH_NAME_HASH = 0x5accc56d14e3983c;
    }
    public static class TASK
    {
        /// <summary>(Ped ped, Ped targetPed, float p2) : void. Name: guide-order-conflict.</summary>
        public const ulong ADD_FLEE_TARGET_PED = 0x7db69a82c6dc136a;
        /// <summary>(int route, int props) : void. Name: corroborated.</summary>
        public const ulong ASSISTED_MOVEMENT_SET_ROUTE_PROPERTIES = 0x48e9d1e42affd287;
        /// <summary>(Ped ped, struct ref1) : bool. Name: corroborated.</summary>
        public const ulong CAN_START_ITEM_INTERACTION = 0x09d93418d2e643b2;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong CLEAR_PED_SECONDARY_TASK = 0x06df28f8e8931309;
        /// <summary>(Ped ped, bool p1, bool p2) : void. Name: corroborated.</summary>
        public const ulong CLEAR_PED_TASKS = 0xe9500d321e10c3ed;
        /// <summary>(Ped ped, bool p1, bool resetCrouch) : void. Name: corroborated.</summary>
        public const ulong CLEAR_PED_TASKS_IMMEDIATELY = 0x834cdf67555cb075;
        /// <summary>(out int taskSequenceId) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong CLEAR_SEQUENCE_TASK = 0x63b77273c7bebdd1;
        /// <summary>(int taskSequenceId) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong CLOSE_SEQUENCE_TASK = 0x619c9f34c618d436;
        /// <summary>(Entity entity0, uint (hash) scenarioHash, Vector3 coords, float heading, long p5, float p6, bool p7) : Entity. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong CREATE_SCENARIO_POINT_HASH = 0xbe24a75e6b48ba31;
        /// <summary>(Entity entity0, Entity entity, uint (hash) scenarioHash, Vector3 coords, float heading, long p6, float p7, bool p8) : Entity. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong CREATE_SCENARIO_POINT_HASH_ATTACHED_TO_ENTITY = 0x658bf9b286b54ec8;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong CUFF_PED = 0x69182e8b867efc85;
        /// <summary>(Entity entity0) : bool. Name: guide-order-conflict.</summary>
        public const ulong DOES_SCENARIO_POINT_EXIST = 0x69186b2e7beb8a53;
        /// <summary>(Ped p0, Vehicle p1, bool p2, bool p3) : bool. Name: inferred-medium.</summary>
        public const ulong DOES_SCRIPTED_COVER_POINT_EXIST_AT_COORDS = 0xaae34b2f8af34c8e;
        /// <summary>(Vector3 vec0, uint (hash) scenarioType, float distance, bool p5, bool p6) : Entity. Name: corroborated.</summary>
        public const ulong FIND_SCENARIO_OF_TYPE_HASH = 0x068f2e6f0acc2970;
        /// <summary>(Vehicle vehicle) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_ACTIVE_VEHICLE_MISSION_TYPE = 0x1a12b354acb51459;
        /// <summary>(Entity entity) : bool. Name: corroborated.</summary>
        public const ulong GET_IS_CARRIABLE_ENTITY = 0xbc363069f33018d4;
        /// <summary>(Ped ped, int taskType) : bool. Name: corroborated.</summary>
        public const ulong GET_IS_TASK_ACTIVE = 0x3855beaa4f89fcce;
        /// <summary>(int name) : bool. Name: corroborated.</summary>
        public const ulong GET_IS_WAYPOINT_RECORDING_LOADED = 0x5ff9c3a234b17417;
        /// <summary>(Ped ped, bool b1) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_ITEM_INTERACTION_ITEM_ID = 0x442ff77c7fbbda3b;
        /// <summary>(Ped ped) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_ITEM_INTERACTION_STATE = 0x390a1492955c235d;
        /// <summary>(Ped ped, out Vector3 distanceRemaining, out bool isPathReady) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_NAVMESH_ROUTE_DISTANCE_REMAINING = 0x238b29d2390a3f43;
        /// <summary>(Ped ped) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_NAVMESH_ROUTE_RESULT = 0xc7d5f0579cd17ce0;
        /// <summary>(Ped ped) : float. Name: corroborated.</summary>
        public const ulong GET_PED_DESIRED_MOVE_BLEND_RATIO = 0x357aec127ae82b59;
        /// <summary>(Ped ped) : int. Name: corroborated.</summary>
        public const ulong GET_PED_WAYPOINT_PROGRESS = 0xaffe1f6bd8df5558;
        /// <summary>(Vector3 pos, float radius, struct scenariosInRadius) : int. Name: corroborated.</summary>
        public const ulong GET_SCENARIO_POINTS_IN_AREA = 0x1421e34acba13c48;
        /// <summary>(int coverpoint) : Vector3. Name: corroborated.</summary>
        public const ulong GET_SCRIPTED_COVER_POINT_COORDS = 0x03d5c17aa6b5efd7;
        /// <summary>(Ped ped, uint (hash) taskHash, bool p2) : int. Name: corroborated.</summary>
        public const ulong GET_SCRIPT_TASK_STATUS = 0x79cd772a880e4147;
        /// <summary>(Ped ped) : int. Name: corroborated.</summary>
        public const ulong GET_SEQUENCE_PROGRESS = 0x01e1caccff56fef3;
        /// <summary>(Vehicle vehicle) : int. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_WAYPOINT_PROGRESS = 0x03991ea667db3007;
        /// <summary>(Vehicle vehicle) : int. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_WAYPOINT_TARGET_POINT = 0x7461a442be949d53;
        /// <summary>(int name, int point) : float. Name: corroborated.</summary>
        public const ulong GET_WAYPOINT_DISTANCE_ALONG_ROUTE = 0x789c1b685a4896fa;
        /// <summary>(float moveBlendRatio) : bool. Name: corroborated.</summary>
        public const ulong IS_MOVE_BLEND_RATIO_RUNNING = 0xfe6656c62b279c93;
        /// <summary>(float moveBlendRatio) : bool. Name: corroborated.</summary>
        public const ulong IS_MOVE_BLEND_RATIO_SPRINTING = 0x0567eb1ddb5d528b;
        /// <summary>(Ped ped, bool scenario) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_ACTIVE_IN_SCENARIO = 0x7d37d33c55eca06b;
        /// <summary>(Ped ped) : int. Name: corroborated.</summary>
        public const ulong IS_PED_BEING_ARRESTED = 0xba0129776f5f60c5;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_CUFFED = 0x436ef97a8b1aa64c;
        /// <summary>(Ped ped, bool p1) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_EXITING_SCENARIO = 0xff376882f3c34d19;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_GETTING_UP = 0x0d0ff113d58b1e2a;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_IN_WRITHE = 0xd91829bf21492ade;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_RUNNING = 0xe890d75d3ad79003;
        /// <summary>(Ped ped, bool b1) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_RUNNING_TASK_ITEM_INTERACTION = 0x0742f4121381b7f0;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_SPRINTING = 0xd3f03e97a81ba832;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_STILL = 0x1070fe7f53d6dac1;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_STRAFING = 0xd21b81f61ba480dd;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_WALKING = 0xd464f8e521b3e7b4;
        /// <summary>(Ped ped, int waypointRecording) : bool. Name: corroborated.</summary>
        public const ulong IS_WAYPOINT_PLAYBACK_GOING_ON_FOR_PED = 0xc23a649b1fc4c0d2;
        /// <summary>(Entity p0, int p1) : bool. Name: corroborated.</summary>
        public const ulong IS_WAYPOINT_PLAYBACK_GOING_ON_FOR_VEHICLE = 0x15d679730aecb6bc;
        /// <summary>(Object object) : void. Name: corroborated.</summary>
        public const ulong MAKE_OBJECT_NOT_CARRIABLE = 0xd6f67cb29840312d;
        /// <summary>(out int taskSequenceId) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong OPEN_SEQUENCE_TASK = 0xd9461ed4177ab5bc;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong PED_HAS_USE_SCENARIO_TASK = 0x37863328d6a1c331;
        /// <summary>(Entity entity, struct args) : void. Name: corroborated.</summary>
        public const ulong PLAY_ENTITY_SCRIPTED_ANIM = 0xb818030e885e113a;
        /// <summary>(int coverpoint) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REMOVE_COVER_POINT = 0xc276e8ea51d7836d;
        /// <summary>(int name) : void. Name: corroborated.</summary>
        public const ulong REMOVE_WAYPOINT_RECORDING = 0x5e3da23700e474b5;
        /// <summary>(int name) : void. Name: corroborated.</summary>
        public const ulong REQUEST_WAYPOINT_RECORDING = 0x4d84a86d611049d1;
        /// <summary>(Ped driver, float cruiseSpeed) : void. Name: corroborated.</summary>
        public const ulong SET_DRIVE_TASK_CRUISE_SPEED = 0x82ce26f7a3647b42;
        /// <summary>(Ped ped, uint (hash) drivingStyle) : void. Name: corroborated.</summary>
        public const ulong SET_DRIVE_TASK_DRIVING_STYLE = 0x827750982531e41c;
        /// <summary>(Ped ped, float maxCruiseSpeed) : void. Name: corroborated.</summary>
        public const ulong SET_DRIVE_TASK_MAX_CRUISE_SPEED = 0x460f48b9bfb5a556;
        /// <summary>(Ped shootingPed, Ped targetPed, Vehicle targetVehicle, Vector3 coords) : void. Name: corroborated.</summary>
        public const ulong SET_MOUNTED_WEAPON_TARGET = 0xd392d44633276de6;
        /// <summary>(Vehicle vehicle0, float nextMoveState) : void. Name: inferred-medium.</summary>
        public const ulong SET_NEXT_DESIRED_MOVE_STATE = 0xf8608bd96bb7a1e7;
        /// <summary>(Ped ped, float newMoveBlendRatio) : void. Name: corroborated.</summary>
        public const ulong SET_PED_DESIRED_MOVE_BLEND_RATIO = 0x8e96ed3ae167d537;
        /// <summary>(int taskSequenceId, int repeatMode) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong SET_SEQUENCE_TO_REPEAT = 0x5be1b518a738f30c;
        /// <summary>(Ped ped, int flag, bool set) : void. Name: corroborated.</summary>
        public const ulong SET_TASK_VEHICLE_CHASE_BEHAVIOR_FLAG = 0xc9f2ce183399a553;
        /// <summary>(Ped ped, float distance) : void. Name: corroborated.</summary>
        public const ulong SET_TASK_VEHICLE_CHASE_IDEAL_PURSUIT_DISTANCE = 0x5341b1229c649bd0;
        /// <summary>(Entity entity, int priority, bool secondary) : void. Name: corroborated.</summary>
        public const ulong STOP_ANIM_PLAYBACK = 0x2dc73a2e11f7366d;
        /// <summary>(Entity entity, int animDictionary, int animationName, float blendDelta) : void. Name: corroborated.</summary>
        public const ulong STOP_ANIM_TASK = 0x2bf15ff56800c95e;
        /// <summary>(Ped ped, float heading, int timeout) : void. Name: corroborated.</summary>
        public const ulong TASK_ACHIEVE_HEADING = 0x6780e0c26c46c5c8;
        /// <summary>(Ped ped, Ped p1, int p2) : void. Name: corroborated.</summary>
        public const ulong TASK_ANIMAL_ALERTED = 0xd0373a9a68626cc8;
        /// <summary>(Ped ped, int p1, int p2, bool p3, bool p4) : void. Name: guide-order-conflict.</summary>
        public const ulong TASK_ANIMAL_UNALERTED = 0xa301e31ade02065d;
        /// <summary>(Ped ped, Ped target) : void. Name: corroborated.</summary>
        public const ulong TASK_ARREST_PED = 0xe87a8d4e0c465875;
        /// <summary>(Ped ped, Ped barkAtTarget, bool b2) : void. Name: corroborated.</summary>
        public const ulong TASK_BARK = 0xc94d0c0d7c403e07;
        /// <summary>(Ped pedDriver, Vehicle vehicle, Vehicle targetVehicle, Ped targetPed, Vector3 coords, int mission, float maxSpeed, uint (hash) drivingStyle, float targetReached, int boatFlags) : void. Name: corroborated.</summary>
        public const ulong TASK_BOAT_MISSION = 0xed8319c0ea379fec;
        /// <summary>(Entity entity, uint (hash) carryConfig, Ped carrier, uint (hash) carriableSlot, int flags) : void. Name: corroborated.</summary>
        public const ulong TASK_CARRIABLE = 0x0ca3380a0f4b08a6;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong TASK_CLEAR_DEFENSIVE_AREA = 0xce2e6e826a593b95;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong TASK_CLEAR_LOOK_AT = 0x4e646976f07fb0e2;
        /// <summary>(Ped ped, bool usePlayerLaunchForce) : void. Name: corroborated.</summary>
        public const ulong TASK_CLIMB = 0xbcaeed0e7626033d;
        /// <summary>(Ped ped, float p1, bool b2, bool p2, float f4, bool p3, Vector3 vec6) : void. Name: corroborated.</summary>
        public const ulong TASK_CLIMB_LADDER = 0xd7a5c7eb49367806;
        /// <summary>(Ped ped, Ped targetPed, long p5, bool p6) : void. Name: corroborated.</summary>
        public const ulong TASK_COMBAT_ANIMAL_CHARGE_PED = 0x30660c9711c55beb;
        /// <summary>(Ped ped, Ped p1, int p2) : void. Name: corroborated.</summary>
        public const ulong TASK_COMBAT_ANIMAL_WARN = 0x8499f169069f0c2a;
        /// <summary>(Ped ped, Vector3 vec1, float f2, int i3, int i4, int i5, int i6, float radius) : void. Name: corroborated.</summary>
        public const ulong TASK_COMBAT_HATED_TARGETS = 0x5d642a687e7d4a9e;
        /// <summary>(Ped ped, Ped targetPed, uint (hash) hash2, int i3, int combatFlags, int threatResponseFlags) : void. Name: corroborated.</summary>
        public const ulong TASK_COMBAT_PED = 0xf8453b7b0e991b7b;
        /// <summary>(Ped targetPed, int p2) : bool. Name: corroborated.</summary>
        public const ulong TASK_CONFRONT = 0x20a33a96c5d5df8e;
        /// <summary>(Ped ped, int duration, Ped pedToCowerFrom, int p3) : void. Name: corroborated.</summary>
        public const ulong TASK_COWER = 0x716f71eac14e0161;
        /// <summary>(Ped driverPed, Ped targetPed, Vehicle targetVehicle, Vector3 target, float distanceToShoot, int pedAccuracy, bool pushUnderneathDrivingTaskIfDriving, uint (hash) firingPattern) : void. Name: corroborated.</summary>
        public const ulong TASK_DRIVE_BY = 0xd88c5e8ed0750f17;
        /// <summary>(Ped ped, int p1) : void. Name: corroborated.</summary>
        public const ulong TASK_DUCK = 0x679453dc5eb4a040;
        /// <summary>(Ped ped, long animScene) : long. Name: corroborated.</summary>
        public const ulong TASK_ENTER_ANIM_SCENE = 0xf9bd99bb3dcd64fd;
        /// <summary>(Ped ped, Vehicle vehicle, int timeout, int seat, float speed, int flag) : void. Name: corroborated.</summary>
        public const ulong TASK_ENTER_VEHICLE = 0xb92f63573df1af55;
        /// <summary>(Ped ped1, Ped ped2, int p2) : void. Name: guide-order-conflict.</summary>
        public const ulong TASK_EVASIVE_ANIM = 0xe43164f7a0dd6d91;
        /// <summary>(Vehicle vehicle, bool b1) : void. Name: corroborated.</summary>
        public const ulong TASK_EVERYONE_LEAVE_VEHICLE = 0x4b46dd8d806c96e5;
        /// <summary>(Ped ped, Vector3 coords, int duration, int p8) : void. Name: corroborated.</summary>
        public const ulong TASK_FLEE_COORD = 0x40b49b1ba7bd7db7;
        /// <summary>(Entity p7, Vector3 vec1, Vector3 vec2, int p10, long p11) : void. Name: corroborated.</summary>
        public const ulong TASK_FLEE_COORD_VIA = 0x82da150ac6f1f496;
        /// <summary>(Ped ped, Ped fleeFromTarget, int p5, int p6) : void. Name: corroborated.</summary>
        public const ulong TASK_FLEE_PED = 0x9202831602bae8a5;
        /// <summary>(Entity p5, Entity p6, Vector3 vec2, int p8, long p9) : void. Name: corroborated.</summary>
        public const ulong TASK_FLEE_PED_VIA = 0xef1b30e2a7fd1f06;
        /// <summary>(Ped ped, float p3, Vector3 vec2, float p5, float p6) : void. Name: corroborated.</summary>
        public const ulong TASK_FLYING_CIRCLE = 0x404713338d66876c;
        /// <summary>(Ped ped, Ped fleeFromTarget) : void. Name: corroborated.</summary>
        public const ulong TASK_FLY_AWAY = 0xa5c3d6831795ac84;
        /// <summary>(Ped ped, float travelMbr, Vector3 coords, bool p5, bool p6) : void. Name: corroborated.</summary>
        public const ulong TASK_FLY_TO_COORD = 0x6258dfbd29303d2a;
        /// <summary>(Ped ped, float targetHeading) : void. Name: corroborated.</summary>
        public const ulong TASK_FOLLOW_NAV_MESH_TO_COORD = 0xb1bb46ecea2c5862;
        /// <summary>(Ped ped, long any1, long any2, long any3, struct args) : void. Name: corroborated.</summary>
        public const ulong TASK_FOLLOW_PAVEMENT_TO_COORD = 0xb18f2271e4eb8abe;
        /// <summary>(Entity entity0, Ped ped, long p1, long p2, struct ref4, long p3, long p4, long p5) : void. Name: inferred-medium.</summary>
        public const ulong TASK_FOLLOW_POINT_ROUTE = 0x11decfabea00d8d0;
        /// <summary>(Ped ped, Entity entity, Vector3 offset, float movementSpeed, int timeout, float stoppingRange, bool p9, bool walkOnly, bool p11, bool p12, bool p13) : void. Name: corroborated.</summary>
        public const ulong TASK_FOLLOW_TO_OFFSET_OF_ENTITY = 0xca847381cfb51bd1;
        /// <summary>(Ped ped, long any1, long any2, long any3, long any4, struct ref5, long any6, long any7, long any8, struct ref9, long any10, long any11, long p1) : void. Name: corroborated.</summary>
        public const ulong TASK_FOLLOW_WAYPOINT_RECORDING_ADVANCED = 0x3e6435adf303ec14;
        /// <summary>(Ped ped, uint (hash) state, bool forceRestart) : void. Name: corroborated.</summary>
        public const ulong TASK_FORCE_MOTION_STATE = 0x0010e854b0fa91e5;
        /// <summary>(Ped ped, Entity entity, int time, float seekRadius, float seekAngleDeg, float moveBlendRatio, int gotoEntityOffsetFlags) : void. Name: inferred-medium.</summary>
        public const ulong TASK_GOTO_ENTITY_OFFSET = 0x021421d81c64b00b;
        /// <summary>(Ped ped, float x, float y, float z, float moveBlendSpeedY, struct ref5, int timeBeforeTeleport, struct ref7, float finalHeading, float targetRadius, int p8) : void. Name: corroborated.</summary>
        public const ulong TASK_GO_STRAIGHT_TO_COORD = 0xb0e190742894a84b;
        /// <summary>(Ped ped, Entity entity, Vector3 coords, float moveBlendRatio, int i4, int time) : void. Name: corroborated.</summary>
        public const ulong TASK_GO_STRAIGHT_TO_COORD_RELATIVE_TO_ENTITY = 0x1fbf2ed19e1c9f48;
        /// <summary>(Ped pedHandle, Vector3 goToLocation, Vector3 focusLocation, float distanceToStopAt, float noRoadsDistance, int navFlags, int taskFlags, uint (hash) firingPattern) : void. Name: corroborated.</summary>
        public const ulong TASK_GO_TO_COORD_AND_AIM_AT_HATED_ENTITIES_NEAR_COORD = 0xe14cce035aaab87f;
        /// <summary>(Ped ped, Vector3 coords, float speed, Entity entity, bool p6, uint (hash) walkingStyle, float p8) : void. Name: corroborated.</summary>
        public const ulong TASK_GO_TO_COORD_ANY_MEANS = 0x8705c177a43bb734;
        /// <summary>(Ped ped, Vector3 coords, float moveBlendRatio, Vehicle vehicle, bool useLongRangeVehiclePathing, uint (hash) drivingFlags, float maxRangeToShootTargets, float extraVehToTargetDistToPreferVehicle, float driveStraightLineDistance, int extraFlags, float warpTimerMS) : void. Name: corroborated.</summary>
        public const ulong TASK_GO_TO_COORD_ANY_MEANS_EXTRA_PARAMS = 0x3024e436e22ba061;
        /// <summary>(Ped ped, Vector3 coords, float moveBlendRatio, Vehicle vehicle, bool useLongRangeVehiclePathing, uint (hash) drivingFlags, float maxRangeToShootTargets, float extraVehToTargetDistToPreferVehicle, float driveStraightLineDistance, int extraFlags, float cruiseSpeed, float targetArriveDist, string str12) : void. Name: inferred-high.</summary>
        public const ulong TASK_GO_TO_COORD_ANY_MEANS_EXTRA_PARAMS_WITH_CRUISE_SPEED = 0xace584fd471329e0;
        /// <summary>(Ped ped, Vector3 coords, Vector3 aimAt, float targetRadius, float slowDistance, int navFlags, int instantBlendToAim, uint (hash) firingPattern, Entity entity8) : void. Name: corroborated.</summary>
        public const ulong TASK_GO_TO_COORD_WHILE_AIMING_AT_COORD = 0xc7a4753feecea54c;
        /// <summary>(Entity entity, Entity target, int duration, float moveBlendRatio, float slowDownDistance) : void. Name: corroborated.</summary>
        public const ulong TASK_GO_TO_ENTITY = 0x14f2e77d95f8edba;
        /// <summary>(Ped ped, Entity entity, Vector3 aim, float targetRadius, float slowDistance, int useNavMesh, int instantBlendToAim, uint (hash) firingPattern) : void. Name: corroborated.</summary>
        public const ulong TASK_GO_TO_ENTITY_WHILE_AIMING_AT_COORD = 0x48c6231afb8fe7cd;
        /// <summary>(int p6) : int. Name: corroborated.</summary>
        public const ulong TASK_GRAPPLE = 0x310515848865d005;
        /// <summary>(Ped ped, Vector3 coords, float heading, float maxPatrolProximity, int timer) : void. Name: corroborated.</summary>
        public const ulong TASK_GUARD_ASSIGNED_DEFENSIVE_AREA = 0x420677642d5df811;
        /// <summary>(Ped ped, float maxPatrolProximity, float defensiveAreaRadius, bool setDefensiveArea) : void. Name: corroborated.</summary>
        public const ulong TASK_GUARD_CURRENT_POSITION = 0x8d1c034bb5a75b85;
        /// <summary>(Ped ped, int duration, Ped facingPed, int timeToFacePed, int flags) : void. Name: corroborated.</summary>
        public const ulong TASK_HANDS_UP = 0x865806ef0d154ce6;
        /// <summary>(Ped pilot, Entity entityToFollow, Vector3 coords) : void. Name: corroborated.</summary>
        public const ulong TASK_HELI_CHASE = 0xc72f525f537c4e24;
        /// <summary>(Ped pilot, Vehicle aircraft, Vehicle targetVehicle, Ped targetPed, Vector3 destination, int missionFlag, float maxSpeed, float radius, float targetHeading, int minHeight, float slowDownDistance, int behaviorFlags, Vector3 vec12, Vector3 vec13) : void. Name: corroborated.</summary>
        public const ulong TASK_HELI_MISSION = 0x785d414b252fd61e;
        /// <summary>(Ped ped, Vector3 vec1, long p4, int p5) : void. Name: corroborated.</summary>
        public const ulong TASK_INVESTIGATE = 0xf2d80404a37aebab;
        /// <summary>(Ped ped, bool unused) : void. Name: corroborated.</summary>
        public const ulong TASK_JUMP = 0xfb1f984ef51bf79e;
        /// <summary>(Ped ped, int i1, bool permanently) : void. Name: corroborated.</summary>
        public const ulong TASK_KNOCKED_OUT = 0xf5b6a5d706fbd80f;
        /// <summary>(Ped ped, int delayTime, int flags) : void. Name: corroborated.</summary>
        public const ulong TASK_LEAVE_ANY_VEHICLE = 0xc090ddb8afb2ab20;
        /// <summary>(Ped ped, Vehicle vehicle, int flags, Ped unkPed, long any4, int i5) : void. Name: corroborated.</summary>
        public const ulong TASK_LEAVE_VEHICLE = 0x5b6f41fd2c24319e;
        /// <summary>(long p6) : int. Name: corroborated.</summary>
        public const ulong TASK_MELEE = 0x4c72e4f5b7d3662f;
        /// <summary>(Ped ped, Vehicle vehicle, int timeOut, int seat, float speed) : void. Name: corroborated.</summary>
        public const ulong TASK_OPEN_VEHICLE_DOOR = 0x5b775f9d69a86e56;
        /// <summary>(Ped ped, bool giveParachuteItem, bool instant) : void. Name: corroborated.</summary>
        public const ulong TASK_PARACHUTE = 0x68117e542d0e3ac3;
        /// <summary>(Ped ped, int ms) : void. Name: corroborated.</summary>
        public const ulong TASK_PAUSE = 0x4f356fbd18c5d992;
        /// <summary>(Ped ped, int taskSequenceId) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong TASK_PERFORM_SEQUENCE = 0x26f275c4a545c679;
        /// <summary>(Ped ped, int taskIndex, int progress1, int progress2) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong TASK_PERFORM_SEQUENCE_FROM_PROGRESS = 0x8cfdcb0f76dde4e9;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong TASK_PERSISTENT_CHARACTER = 0x42763c27bc6e8ff3;
        /// <summary>(Ped pilot, Vehicle aircraft, Vehicle targetVehicle, Ped targetPed, Vector3 destination, int missionFlag, float targetHeading, float maxZ, float minZ, int precise, Vector3 vec10, Vector3 vec11) : void. Name: corroborated.</summary>
        public const ulong TASK_PLANE_MISSION = 0xab17c477dc8fc32e;
        /// <summary>(Ped pilot, Vehicle aircraft, Vector3 vec2, Vector3 coords, float targetReached) : void. Name: inferred-medium.</summary>
        public const ulong TASK_PLANE_TAXI = 0xbf6ee7295731a94a;
        /// <summary>(Ped ped, Vector3 coords, int i2) : void. Name: inferred-medium.</summary>
        public const ulong TASK_PLANT_BOMB = 0x77f8b2c300962d33;
        /// <summary>(Ped ped, bool p1) : bool. Name: inferred-medium.</summary>
        public const ulong TASK_POLICE = 0xa3f46d34a1c2db17;
        /// <summary>(Ped ped, Vector3 coords, int timeout, bool p5, float p6, bool p7, bool p8, int coverpoint, bool p10, bool p11, bool p12) : void. Name: corroborated.</summary>
        public const ulong TASK_PUT_PED_DIRECTLY_INTO_COVER = 0x941e0131be8dc6c1;
        /// <summary>(int p6) : void. Name: corroborated.</summary>
        public const ulong TASK_PUT_PED_DIRECTLY_INTO_GRAPPLE = 0x776285a45fa0c0df;
        /// <summary>(int aiCombatFlags) : void. Name: corroborated.</summary>
        public const ulong TASK_PUT_PED_DIRECTLY_INTO_MELEE = 0x789001c6e3932eb5;
        /// <summary>(Ped ped, float minHeightAboveGround) : void. Name: corroborated.</summary>
        public const ulong TASK_RAPPEL_FROM_HELI = 0xed06e9b6f696c4fc;
        /// <summary>(Ped ped, Entity reactingTo, Vector3 coords, uint (hash) reactionNameHash, float p6, float p7, int p8) : void. Name: corroborated.</summary>
        public const ulong TASK_REACT = 0x6df1e48f3b3cd3ce;
        /// <summary>(Ped ped, bool drawWeapon) : void. Name: corroborated.</summary>
        public const ulong TASK_RELOAD_WEAPON = 0xa94632d29d2d6e90;
        /// <summary>(Ped ped, Entity entity, float p2, float p3, float p4) : void. Name: corroborated.</summary>
        public const ulong TASK_SEEK_CLEAR_LOS_TO_ENTITY = 0x9773df5b7280d59c;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong TASK_SET_BLOCKING_OF_NON_TEMPORARY_EVENTS = 0x677ce2966f2dea9e;
        /// <summary>(Ped ped, Vector3 coords, float radius) : void. Name: corroborated.</summary>
        public const ulong TASK_SET_SPHERE_DEFENSIVE_AREA = 0x74ad565b6cc3f9ae;
        /// <summary>(Ped ped, int p1, bool p2) : void. Name: corroborated.</summary>
        public const ulong TASK_SHOCKING_EVENT_REACT = 0x27c7f9a4badbe634;
        /// <summary>(Ped ped, struct args) : void. Name: guide-order-conflict.</summary>
        public const ulong TASK_SHOOT_WITH_WEAPON = 0xd675188df7556a17;
        /// <summary>(Ped ped, Vehicle vehicle, int useAlternateShuffle) : void. Name: corroborated.</summary>
        public const ulong TASK_SHUFFLE_TO_NEXT_VEHICLE_SEAT = 0x4259bc148557fdf6;
        /// <summary>(Ped ped, bool instant) : void. Name: corroborated.</summary>
        public const ulong TASK_SKY_DIVE = 0x1ac94f5f9fe8c930;
        /// <summary>(Ped ped, int time) : void. Name: corroborated.</summary>
        public const ulong TASK_STAND_STILL = 0x126ce6a66e641ec1;
        /// <summary>(Ped ped, uint (hash) scenarioHash, Vector3 coords, float heading, int duration, bool sittingScenario, bool teleport, int p9, float p10, bool p11) : void. Name: corroborated.</summary>
        public const ulong TASK_START_SCENARIO_AT_POSITION = 0xcb50c32eb2e09e03;
        /// <summary>(Ped ped, uint (hash) scenarioHash, int duration, bool playEnterAnim, uint (hash) conditionalHash, float heading, bool p6) : void. Name: corroborated.</summary>
        public const ulong TASK_START_SCENARIO_IN_PLACE_HASH = 0xedd6eab0adb4abc9;
        /// <summary>(Ped ped, int bait, struct ref2) : void. Name: corroborated.</summary>
        public const ulong TASK_SWAP_FISHING_BAIT = 0x58d8dd25d3d753cf;
        /// <summary>(Ped ped, Vector3 coords, int duration) : void. Name: corroborated.</summary>
        public const ulong TASK_TURN_PED_TO_FACE_COORD = 0xf53c7a8ee2256cf5;
        /// <summary>(Ped ped, Entity targetEntity, int duration, float p3, float p4, float p5) : void. Name: corroborated.</summary>
        public const ulong TASK_TURN_PED_TO_FACE_ENTITY = 0xeeacac53a52dc2bf;
        /// <summary>(Ped ped, float p1, float p2, int p3) : void. Name: corroborated.</summary>
        public const ulong TASK_TURN_TO_FACE_CLOSEST_PED = 0x2422c90d7be86be6;
        /// <summary>(Entity entity0, Ped ped, float distance, int p5, bool p6, bool p7, bool p8) : void. Name: corroborated.</summary>
        public const ulong TASK_USE_NEAREST_SCENARIO_CHAIN_TO_COORD = 0x818fd74c6025e4c2;
        /// <summary>(Ped ped, Vector3 coords, float distance, int duration, bool p6, bool p7, bool p8, bool p9) : void. Name: corroborated.</summary>
        public const ulong TASK_USE_NEAREST_SCENARIO_TO_COORD = 0x9991d4f1cdd40215;
        /// <summary>(Ped ped, Vector3 coords, float distance, int duration, bool p6, bool p7, bool p8, bool p9) : void. Name: corroborated.</summary>
        public const ulong TASK_USE_NEAREST_SCENARIO_TO_COORD_WARP = 0xc094893ca71d1f0d;
        /// <summary>(Ped ped, Entity entity1, int conditionalAnim, int p3, bool p4, bool p5, uint (hash) p6, bool p7, float p8, bool b9, bool p9) : void. Name: corroborated.</summary>
        public const ulong TASK_USE_SCENARIO_POINT = 0xb4957de3332519cd;
        /// <summary>(Ped ped, Vector3 coords) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_AIM_AT_COORD = 0x07bb43f0bb83e161;
        /// <summary>(Ped ped, Ped target) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_AIM_AT_PED = 0xd4f74f681be77aa6;
        /// <summary>(Ped driver, Entity targetEnt, int i2) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_CHASE = 0xfc9c4cacc3f7571c;
        /// <summary>(Ped driver, Vehicle vehicle, Vector3 coords, float p5, float p6, uint (hash) flag, bool b6) : void. Name: guide-order-conflict.</summary>
        public const ulong TASK_VEHICLE_DRIVE_STRAIGHT_TO_POINT = 0x69a0f5d6f7600d04;
        /// <summary>(Ped ped, Vehicle vehicle, Vector3 coords, float speed, int drivingStyle, uint (hash) vehicleModel, int drivingMode, float stopRange, float straightLineDist) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_DRIVE_TO_COORD = 0x9a6288581d5d55d0;
        /// <summary>(Ped driver, Vehicle vehicle, Vector3 coords, float speed, uint (hash) drivingFlags, int p7, float stoppingRange1, float stoppingRange2, bool b8, bool p10) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_DRIVE_TO_DESTINATION = 0xebcaba7c80dbe5f2;
        /// <summary>(Ped ped, Vehicle vehicle, float speed, uint (hash) drivingStyle, bool b4) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_DRIVE_WANDER = 0x62cc82ffb7febd6a;
        /// <summary>(Ped ped, Vehicle vehicle, Vehicle targetVehicle, int drivingStyle, float minDistance, uint (hash) minHeightAboveTerrain, float noRoadsDistance) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_ESCORT = 0xa0cfdbfff0591b48;
        /// <summary>(Ped driver, Vehicle vehicle, Entity targetEntity, float speed, uint (hash) drivingStyle, int minDistance, bool b6) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_FOLLOW = 0xf9d91c4903aba560;
        /// <summary>(Ped ped, Vehicle vehicle, Vector3 coords, float speed, uint (hash) behaviorFlag, float stoppingRange) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_GOTO_NAVMESH = 0xc3101d11e6a5114e;
        /// <summary>(Ped driver, Vehicle vehicle, Vehicle vehicleTarget, int missionType, float cruiseSpeed, uint (hash) drivingStyle, float targetReached, float straightLineDistance, bool DriveAgainstTraffic) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_MISSION = 0x10c943219a6bd81f;
        /// <summary>(Ped ped, Vehicle vehicle, Vector3 coords, int mission, float cruiseSpeed, uint (hash) drivingStyle, float targetReached, float straightLineDistance, bool DriveAgainstTraffic) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_MISSION_COORS_TARGET = 0x88ce073c0f50df55;
        /// <summary>(Ped ped, Vehicle vehicle, Ped pedTarget, int missionType, float maxSpeed, uint (hash) drivingStyle, float minDistance, float straightLineDistance, bool DriveAgainstTraffic) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_MISSION_PED_TARGET = 0x0ea29a856babad72;
        /// <summary>(Ped ped, Vehicle vehicle, Vector3 coords, float heading, int mode, float radius, bool keepEngineOn) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_PARK = 0x9715c8b1f0c1cb16;
        /// <summary>(Ped ped, Vector3 coords, float fireTolerance) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_SHOOT_AT_COORD = 0x2c636492ae6f8691;
        /// <summary>(Ped ped, Ped target, float fireTolerance) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_SHOOT_AT_PED = 0x778deb27ef54ef84;
        /// <summary>(Ped driver, Vehicle vehicle, int action, int time) : void. Name: corroborated.</summary>
        public const ulong TASK_VEHICLE_TEMP_ACTION = 0x4cc61ed63bd62311;
        /// <summary>(Ped ped, Entity entity) : void. Name: corroborated.</summary>
        public const ulong TASK_WALK_AWAY = 0xe197a706fb530538;
        /// <summary>(Ped ped, Ped p1, bool p2, bool p3) : void. Name: corroborated.</summary>
        public const ulong TASK_WANDER_AND_CONVERSE_WITH_PED = 0xf78ce8cd753892eb;
        /// <summary>(Ped ped, Vector3 coords, float radius, float p5, float p6, bool p7) : void. Name: corroborated.</summary>
        public const ulong TASK_WANDER_IN_AREA = 0x5c5f0cea1fabcb93;
        /// <summary>(Ped ped, int volume, float p2, float p3, bool p4) : void. Name: corroborated.</summary>
        public const ulong TASK_WANDER_IN_VOLUME = 0x884d7bdb6025e978;
        /// <summary>(Ped ped, float heading, int flags) : void. Name: corroborated.</summary>
        public const ulong TASK_WANDER_STANDARD = 0xd8b095e444631f88;
        /// <summary>(Ped ped, float p1) : void. Name: corroborated.</summary>
        public const ulong TASK_WANDER_SWIM = 0x74380fc4ad815c24;
        /// <summary>(Ped ped, Vehicle vehicle, int seat) : void. Name: corroborated.</summary>
        public const ulong TASK_WARP_PED_INTO_VEHICLE = 0xee3a097b6582f6eb;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong UNCUFF_PED = 0x707803b098bf90d3;
        /// <summary>(Ped ped, int duration) : void. Name: corroborated.</summary>
        public const ulong UPDATE_TASK_HANDS_UP_DURATION = 0x876c37cb56703502;
        /// <summary>(Ped ped, Vector3 coords) : void. Name: inferred-medium.</summary>
        public const ulong UPDATE_TASK_SWEEP_AIM_POSITION = 0x2018d503e01ec7b9;
        /// <summary>(int waypointRecording, bool p1, float p2, float p3, bool b4, bool b5, bool p4) : void. Name: corroborated.</summary>
        public const ulong USE_WAYPOINT_RECORDING_AS_ASSISTED_MOVEMENT_ROUTE = 0x94ef6a4aa5cac471;
        /// <summary>(Vehicle vehicle) : bool. Name: corroborated.</summary>
        public const ulong VEHICLE_WAYPOINT_PLAYBACK_GET_IS_PAUSED = 0xe74f4f76b292cf54;
        /// <summary>(Vehicle vehicle, float speed) : void. Name: corroborated.</summary>
        public const ulong VEHICLE_WAYPOINT_PLAYBACK_OVERRIDE_SPEED = 0x1f5bce28ede0fa6c;
        /// <summary>(Vehicle vehicle) : void. Name: corroborated.</summary>
        public const ulong VEHICLE_WAYPOINT_PLAYBACK_PAUSE = 0x8c99943a75b1953c;
        /// <summary>(Vehicle vehicle) : void. Name: corroborated.</summary>
        public const ulong VEHICLE_WAYPOINT_PLAYBACK_RESUME = 0x87c62b6d23fb0355;
        /// <summary>(Vehicle vehicle) : void. Name: corroborated.</summary>
        public const ulong VEHICLE_WAYPOINT_PLAYBACK_USE_DEFAULT_SPEED = 0x2d7b769ca314da58;
        /// <summary>(Ped ped) : bool. Name: inferred-medium.</summary>
        public const ulong WAYPOINT_PLAYBACK_GET_IS_AIMING = 0xf2c2773992b8f9d5;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong WAYPOINT_PLAYBACK_GET_IS_PAUSED = 0x2bc0fe348fec8a58;
        /// <summary>(Ped ped, float speed, bool p2, float p3, bool p4) : void. Name: corroborated.</summary>
        public const ulong WAYPOINT_PLAYBACK_OVERRIDE_SPEED = 0x0587717a8282d4b8;
        /// <summary>(Ped ped, bool p1, bool p2, bool p3) : void. Name: corroborated.</summary>
        public const ulong WAYPOINT_PLAYBACK_PAUSE = 0x55f9012af0cbdab9;
        /// <summary>(Ped ped, bool p1, int p2, int p3) : void. Name: corroborated.</summary>
        public const ulong WAYPOINT_PLAYBACK_RESUME = 0xb3ab82d2dbb08f37;
        /// <summary>(Ped ped, Ped target, bool p2, float f3) : void. Name: corroborated.</summary>
        public const ulong WAYPOINT_PLAYBACK_START_AIMING_AT_PED = 0x83c662d6df1ccf6c;
        /// <summary>(Ped ped, Vector3 coords, bool p4, uint (hash) firingPattern, float f4) : void. Name: corroborated.</summary>
        public const ulong WAYPOINT_PLAYBACK_START_SHOOTING_AT_COORD = 0x3362498efa85da30;
        /// <summary>(Ped p0, Entity p1, bool p2, uint (hash) p3, float p4) : void. Name: corroborated.</summary>
        public const ulong WAYPOINT_PLAYBACK_START_SHOOTING_AT_ENTITY = 0xe3ee692db50ba708;
        /// <summary>(Ped ped, Ped ped2, bool p2, uint (hash) hash3, float f4) : void. Name: corroborated.</summary>
        public const ulong WAYPOINT_PLAYBACK_START_SHOOTING_AT_PED = 0xf07c6f2318f45846;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong WAYPOINT_PLAYBACK_STOP_AIMING_OR_SHOOTING = 0x14471d15b8105fbf;
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong WAYPOINT_PLAYBACK_USE_DEFAULT_SPEED = 0x4ed2f7ff9a6627cb;
        /// <summary>(int name, Vector3 coords, out int point, int i3, int i4) : bool. Name: corroborated.</summary>
        public const ulong WAYPOINT_RECORDING_GET_CLOSEST_WAYPOINT = 0xf7e0789049d65d67;
        /// <summary>(int name, int point, out Vector3 coord) : bool. Name: corroborated.</summary>
        public const ulong WAYPOINT_RECORDING_GET_COORD = 0xa36f4c9ed04768bf;
        /// <summary>(int name, out int points) : bool. Name: corroborated.</summary>
        public const ulong WAYPOINT_RECORDING_GET_NUM_POINTS = 0xfe5f8dcbacbcacd3;
        /// <summary>(int name, int point) : float. Name: corroborated.</summary>
        public const ulong WAYPOINT_RECORDING_GET_SPEED_AT_POINT = 0x43cc5356ffa9dd51;
        /// <summary>(Ped ped, Vector3 coords, float p4) : void. Name: guide.</summary>
        public const ulong _ADD_FLEE_TARGET_COORDS = 0x312c8da5170e5a4b;
        /// <summary>(Vehicle vehicle) : void. Name: guide.</summary>
        public const ulong _CLEAR_VEHICLE_TASKS = 0x7283aad6ebe439b3;
        /// <summary>(Vehicle vehicle) : void. Name: guide.</summary>
        public const ulong _CLEAR_VEHICLE_TASKS_SECONDARY = 0xf5a0b2e8145df7e1;
        /// <summary>(struct ref0) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _DELETE_SCENARIO_POINT = 0xb0a5fd7c7e6b7201;
        /// <summary>(uint (hash) scenarioGroup) : bool. Name: guide.</summary>
        public const ulong _DOES_SCENARIO_GROUP_EXIST_HASH = 0xc965d763891674ad;
        /// <summary>() : int. Name: guide.</summary>
        public const ulong _GET_HOLD_TO_REEL_SETTING_ENABLED = 0x705ad601a6ad205c;
        /// <summary>(Ped ped, uint (hash) item) : Entity. Name: guide.</summary>
        public const ulong _GET_ITEM_INTERACTION_ENTITY_FROM_PED = 0x58eb2497fa5feff1;
        /// <summary>(long any0, int scenario) : Ped. Name: guide.</summary>
        public const ulong _GET_PED_USING_SCENARIO_POINT = 0xac964f1da459a66a;
        /// <summary>(Entity entity0, bool p1) : Vector3. Name: guide.</summary>
        public const ulong _GET_SCENARIO_POINT_COORDS = 0xde9f8fd657bad22c;
        /// <summary>(Entity entity0) : Entity. Name: guide.</summary>
        public const ulong _GET_SCENARIO_POINT_ENTITY = 0x1682c3978b98e9a1;
        /// <summary>(Entity entity0, bool p1) : float. Name: guide.</summary>
        public const ulong _GET_SCENARIO_POINT_HEADING = 0xb4557a3c46c158e7;
        /// <summary>(Ped ped, bool p1) : Entity. Name: guide.</summary>
        public const ulong _GET_SCENARIO_POINT_PED_IS_USING = 0x90adca6520866cca;
        /// <summary>(long any0, int scenario) : uint (hash). Name: guide.</summary>
        public const ulong _GET_SCENARIO_POINT_TYPE = 0x5197855056dbaf4a;
        /// <summary>(Ped ped) : int. Name: guide.</summary>
        public const ulong _GET_SCENARIO_POINT_TYPE_PED_IS_USING = 0xaa78625dd2fa8e44;
        /// <summary>(Ped ped, uint (hash) task) : float. Name: guide.</summary>
        public const ulong _GET_SCRIPT_TASK_ACTION_TIME = 0xda0746bd58ef23a2;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _GET_TASK_COMBAT_READY_TO_SHOOT = 0xe26c9985a159aa0f;
        /// <summary>(uint (hash) carriableConfig, Entity entity1) : bool. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _HAS_REQUESTED_CARRIABLE_CONFIG_LOADED = 0x7b5833a6470ad5c0;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _IS_PED_ARRESTING_ANY_PED = 0x2ad242da563387a9;
        /// <summary>(Ped ped, Vector3 coords, float radius) : bool. Name: guide.</summary>
        public const ulong _IS_PED_LOOKING_AT_COORD = 0x1c090f3baf70afac;
        /// <summary>(Entity entity0) : bool. Name: guide.</summary>
        public const ulong _IS_SCENARIO_POINT_ACTIVE = 0xa9ff9af6f33c92be;
        /// <summary>(long any0, int scenario, int flag) : bool. Name: guide.</summary>
        public const ulong _IS_SCENARIO_POINT_FLAG_SET = 0xd047f9af7a963c72;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _PED_IS_IN_SCENARIO_BASE = 0x7648196afd1444c6;
        /// <summary>(uint (hash) carriableConfig, Entity entity1) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _REQUEST_CARRIABLE_CONFIG = 0xb91e61d3008ba4fc;
        /// <summary>(Ped ped, int withoutBuoy, bool instantly) : bool. Name: guide.</summary>
        public const ulong _SET_FISHING_BAIT = 0x9c1989d664f3805f;
        /// <summary>(Ped ped, uint (hash) itemInteractionState, float p2) : void. Name: guide.</summary>
        public const ulong _SET_ITEM_INTERACTION_STATE = 0xcac66a344cac8f2a;
        /// <summary>(uint (hash) scenarioGroup, bool toggle) : void. Name: guide.</summary>
        public const ulong _SET_SCENARIO_GROUP_ENABLED_HASH = 0x9154773266da1224;
        /// <summary>(Entity entity0, bool active) : void. Name: guide.</summary>
        public const ulong _SET_SCENARIO_POINT_ACTIVE = 0xfb06c111111b7d6c;
        /// <summary>(Entity entity0, int flag, bool value) : void. Name: guide.</summary>
        public const ulong _SET_SCENARIO_POINT_FLAG = 0x3deea2cba50e6493;
        /// <summary>(Ped ped, Vehicle vehicle, int p2, int p3, float f4, int boardingFlags) : void. Name: guide.</summary>
        public const ulong _TASK_BOARD_VEHICLE = 0x7c8340831ac2e852;
        /// <summary>(Entity p0, Vehicle vehicle, int p2, int p3, float p4, int p5) : void. Name: guide.</summary>
        public const ulong _TASK_DISEMBARK_VEHICLE = 0x4a5be6d558397ab4;
        /// <summary>(Ped ped, Entity targetEntity, int durationMs, int p3, bool p4) : void. Name: guide.</summary>
        public const ulong _TASK_FORCE_FIRE_AT_ENTITY_WHILE_AIMING = 0xce08ad99dbe913d0;
        /// <summary>(Ped ped, int volume, Entity entity2, float heading, float patrolProximity, int duration) : void. Name: guide.</summary>
        public const ulong _TASK_GUARD_DEFENSIVE_AREA = 0x89453293e0364cc6;
        /// <summary>(Ped victim, Ped attacker, int p2, bool p3, bool p4, bool everyFrame, bool p6, bool p7) : bool. Name: guide.</summary>
        public const ulong _TASK_INTIMIDATED_2 = 0xe88e5d776cc533e5;
        /// <summary>(Ped ped, Vector3 coords, Entity entity) : void. Name: guide.</summary>
        public const ulong _TASK_JUMP_2 = 0xec828dab6ef7cefc;
        /// <summary>(Ped ped, int i1) : void. Name: guide.</summary>
        public const ulong _TASK_KNOCKED_OUT_SET_DURATION = 0x1e908484004adf5c;
        /// <summary>(Ped ped, float tuning) : void. Name: guide.</summary>
        public const ulong _TASK_KNOCKED_OUT_SET_TUNING = 0x3ce6c12574e0209c;
        /// <summary>(Entity p0, int p1, float p2, float p3) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _TASK_PERFORM_SEQUENCE_2 = 0x6291cf62b03f5079;
        /// <summary>(Entity entity0, Entity entity1, Ped ped, Vector3 coords, Vector3 from, int timeout, bool p10, long p11, bool p12, bool p13, int p14, bool p15, bool p16, bool p17) : void. Name: guide.</summary>
        public const ulong _TASK_PUT_PED_DIRECTLY_INTO_COVER_FROM_COORDS = 0x460656842075a7aa;
        /// <summary>(Ped ped, Entity p1, string p2, int p3, bool p4, float p5, bool p6) : void. Name: guide.</summary>
        public const ulong _TASK_START_SCENARIO_IN_PLACE_2 = 0xd3102dea56e81c60;
        /// <summary>(Vehicle vehicle, Vector3 coords) : void. Name: guide.</summary>
        public const ulong _TASK_VEHICLE_ADD_NEXT_DESTINATION = 0x143ae814e2eda7eb;
        /// <summary>(Ped ped, Vector3 vec1, float p4, int p5, int p6, float p7, float p8) : void. Name: guide.</summary>
        public const ulong _TASK_VEHICLE_DRIVE_TO_COORD_2 = 0x04efa25d0fef70fe;
        /// <summary>(Vehicle vehicle, Vector3 coords, float speed, uint (hash) p5, int p6, float p7, float p8) : void. Name: guide.</summary>
        public const ulong _TASK_VEHICLE_DRIVE_TO_DESTINATION_2 = 0x2c331d45c6ef8c46;
        /// <summary>(Vehicle vehicle, Vector3 coords, float p4, float p5, uint (hash) p6) : void. Name: guide.</summary>
        public const ulong _TASK_VEHICLE_DRIVE_TO_POINT_2 = 0xe17418369adb5767;
    }
    public static class TXD
    {
        /// <summary>(uint (hash) txdHash) : bool. Name: corroborated.</summary>
        public const ulong DOES_STREAMED_TXD_EXIST = 0x883d2d2f45fe9c4d;
        /// <summary>(uint (hash) txdHash) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong HAS_STREAMED_TXD_LOADED = 0xeaf6001b418da6e2;
        /// <summary>(uint (hash) txdHash, bool p1) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REQUEST_STREAMED_TXD = 0x4b9ba7b224e42f80;
        /// <summary>(uint (hash) txdHash) : void. Name: guide-order-conflict. Needs a script thread: refused.</summary>
        public const ulong SET_STREAMED_TXD_AS_NO_LONGER_NEEDED = 0x089d534d7dcd0c82;
    }
    public static class UIAPPS
    {
        /// <summary>() : bool. Name: guide.</summary>
        public const ulong _CLOSE_ALL_UIAPPS = 0xdcf3a5ed52848f08;
    }
    public static class UIEVENTS
    {
        /// <summary>(uint (hash) hash) : bool. Name: guide-order-conflict.</summary>
        public const ulong EVENTS_UI_IS_PENDING = 0x9c0d08dd9812a586;
        /// <summary>(uint (hash) hash, struct eventData) : bool. Name: guide-order-conflict.</summary>
        public const ulong EVENTS_UI_PEEK_MESSAGE = 0x0d8086c86fdc8efc;
        /// <summary>(uint (hash) hash) : void. Name: guide-order-conflict.</summary>
        public const ulong EVENTS_UI_POP_MESSAGE = 0x0b7137c67175dc96;
    }
    public static class UILOG
    {
        /// <summary>() : void. Name: guide.</summary>
        public const ulong _UILOG_CLEAR_CACHED_OBJECTIVE = 0xd884be07200f2be8;
        /// <summary>(int i0) : void. Name: guide.</summary>
        public const ulong _UILOG_PRINT_CACHED_OBJECTIVE = 0x2138e9ff1666faad;
    }
    public static class UNLOCK
    {
        /// <summary>(uint (hash) unlockHash, int i1) : bool. Name: corroborated.</summary>
        public const ulong UNLOCK_IS_UNLOCKED = 0x49fbf18a3b499f38;
        /// <summary>(uint (hash) unlockHash, int i1) : bool. Name: corroborated.</summary>
        public const ulong UNLOCK_IS_VISIBLE = 0x8a50f6947a775eb4;
        /// <summary>(int i0, uint (hash) unlockHash) : bool. Name: guide.</summary>
        public const ulong _UNLOCK_IS_LOOTABLE = 0xf99faf219940e681;
        /// <summary>(int i0, uint (hash) unlockHash) : bool. Name: guide.</summary>
        public const ulong _UNLOCK_IS_NEW = 0x855b62159bbe9945;
    }
    public static class VEHICLE
    {
        /// <summary>(Vehicle vehicle, bool b1) : bool. Name: corroborated.</summary>
        public const ulong ARE_ANY_VEHICLE_SEATS_FREE = 0xa5e49bd65f5bdbaf;
        /// <summary>(Vehicle vehicle, bool p1) : bool. Name: inferred-medium.</summary>
        public const ulong ARE_PLANE_CONTROL_PANELS_INTACT = 0x5d6e3ed8190fb1a0;
        /// <summary>(Vehicle plane) : bool. Name: inferred-medium.</summary>
        public const ulong ARE_WINGS_OF_PLANE_INTACT = 0x4563a26f481c4259;
        /// <summary>(Vehicle vehicle, Entity entity) : void. Name: inferred-high.</summary>
        public const ulong ATTACH_CONTAINER_TO_HANDLER_FRAME_WHEN_LINED_UP = 0x3834f382e4af4596;
        /// <summary>(Vehicle vehicle, Vehicle trailer, float radius) : void. Name: inferred-high.</summary>
        public const ulong ATTACH_VEHICLE_TO_TRAILER = 0x7423906e9a963923;
        /// <summary>(Vehicle vehicle, float distance, int duration, bool b3, bool p3) : void. Name: corroborated.</summary>
        public const ulong BRING_VEHICLE_TO_HALT = 0x61cd95dfd9f4170f;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong DELETE_ALL_TRAINS = 0x7a0e80085cedf5ec;
        /// <summary>(struct train) : void. Name: corroborated.</summary>
        public const ulong DELETE_MISSION_TRAIN = 0xf8174a8ff2c9cf04;
        /// <summary>(struct vehicle) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong DELETE_VEHICLE = 0x73b58f071df56f62;
        /// <summary>(Vehicle vehicle, bool isAudible, bool isInvisible, Entity entity3) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong EXPLODE_VEHICLE = 0x13a896288a231261;
        /// <summary>(Vector3 coords, float radius, uint (hash) modelHash, int flags) : Vehicle. Name: corroborated.</summary>
        public const ulong GET_CLOSEST_VEHICLE = 0xc9bae7e4ad0ba2fc;
        /// <summary>(Vehicle vehicle) : Ped. Name: corroborated.</summary>
        public const ulong GET_DRIVER_OF_VEHICLE = 0x9c8175d8d69c4a3e;
        /// <summary>(Vehicle p0) : Entity. Name: inferred-medium.</summary>
        public const ulong GET_ENTITY_ATTACHED_TO_CARGOBOB = 0x6f01e9e1dd20e629;
        /// <summary>(Vehicle towTruck) : Entity. Name: inferred-medium.</summary>
        public const ulong GET_ENTITY_ATTACHED_TO_TOW_TRUCK = 0xc0a55e5736330e13;
        /// <summary>(Vehicle vehicle) : int. Name: inferred-medium.</summary>
        public const ulong GET_LANDING_GEAR_STATE = 0xe0a329f24c24000f;
        /// <summary>(Vehicle vehicle, int seatIndex) : Ped. Name: corroborated.</summary>
        public const ulong GET_LAST_PED_IN_VEHICLE_SEAT = 0x011502588ba7c4e6;
        /// <summary>(Vehicle vehicle) : int. Name: inferred-medium.</summary>
        public const ulong GET_NUMBER_OF_VEHICLE_COLOURS = 0xed2a9000e44053eb;
        /// <summary>(Vehicle vehicle) : int. Name: inferred-medium.</summary>
        public const ulong GET_NUMBER_OF_VEHICLE_DOORS = 0x187c68171888220c;
        /// <summary>(Vehicle vehicle, int seatIndex) : Ped. Name: corroborated.</summary>
        public const ulong GET_PED_IN_VEHICLE_SEAT = 0x8f49ac9944bf22dd;
        /// <summary>(Vehicle train, int trailerNumber) : Vehicle. Name: corroborated.</summary>
        public const ulong GET_TRAIN_CARRIAGE = 0xb3246cd32f04f6c5;
        /// <summary>(Vehicle vehicle, int i1) : float. Name: inferred-medium.</summary>
        public const ulong GET_VEHICLE_ACCELERATION = 0xd4d958dc886674c1;
        /// <summary>(Vehicle cargobob) : Vehicle. Name: inferred-high.</summary>
        public const ulong GET_VEHICLE_ATTACHED_TO_CARGOBOB = 0xa6c187f86ae53d5f;
        /// <summary>(Vehicle vehicle) : float. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_BODY_HEALTH = 0x81cc3e91bdeec47a;
        /// <summary>(Vehicle vehicle, out int colorPrimary, out int colorSecondary) : void. Name: inferred-medium.</summary>
        public const ulong GET_VEHICLE_COLOURS = 0x9cd285459f2c40f9;
        /// <summary>(Vehicle vehicle, Ped player) : bool. Name: inferred-medium.</summary>
        public const ulong GET_VEHICLE_DOORS_LOCKED_FOR_PLAYER = 0xbe533ec3a71e2b6e;
        /// <summary>(Vehicle vehicle) : int. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_DOOR_LOCK_STATUS = 0xb0db962c379802eb;
        /// <summary>(Vehicle vehicle) : float. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_ENGINE_HEALTH = 0xbc4ddf7e6f240053;
        /// <summary>(Vehicle vehicle) : float. Name: inferred-high.</summary>
        public const ulong GET_VEHICLE_ENVEFF_SCALE = 0xc69fd0ac27ebdcdc;
        /// <summary>(Vehicle vehicle) : float. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_ESTIMATED_MAX_SPEED = 0x6ead60f401ad0cbb;
        /// <summary>(Vehicle vehicle, int doorId) : int. Name: inferred-medium.</summary>
        public const ulong GET_VEHICLE_INDIVIDUAL_DOOR_LOCK_STATUS = 0xe972168150b97ef6;
        /// <summary>(long p0) : bool. Name: inferred-medium.</summary>
        public const ulong GET_VEHICLE_IS_DUMMY = 0x34ec359184e16ae4;
        /// <summary>(Vehicle vehicle) : uint (hash). Name: inferred-medium.</summary>
        public const ulong GET_VEHICLE_LAYOUT_HASH = 0xb9de77e58b70307f;
        /// <summary>(Vehicle vehicle) : int. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_MAX_NUMBER_OF_PASSENGERS = 0xea19d1f9563aa0e3;
        /// <summary>(uint (hash) modelHash) : int. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_MODEL_NUMBER_OF_SEATS = 0x00c5e83c65a878c9;
        /// <summary>(Vehicle vehicle) : int. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_NUMBER_OF_PASSENGERS = 0x8832864da60c0e9a;
        /// <summary>(Vehicle vehicle) : float. Name: inferred-medium.</summary>
        public const ulong GET_VEHICLE_NUM_OF_BROKEN_LOOSEN_PARTS = 0x44d7211106d733b8;
        /// <summary>(Vehicle vehicle) : int. Name: inferred-medium.</summary>
        public const ulong GET_VEHICLE_NUM_OF_BROKEN_OFF_PARTS = 0x0c94a506aa60a6c2;
        /// <summary>(Vehicle vehicle) : float. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_PETROL_TANK_HEALTH = 0x92af6741e1a564ca;
        /// <summary>(Vehicle vehicle) : uint (hash). Name: inferred-medium.</summary>
        public const ulong GET_VEHICLE_PLATE_TYPE = 0x326d86ce4371b078;
        /// <summary>(Vehicle vehicle, struct trailer) : bool. Name: corroborated.</summary>
        public const ulong GET_VEHICLE_TRAILER_VEHICLE = 0x613cf8be307985dc;
        /// <summary>(Vehicle vehicle) : bool. Name: inferred-medium.</summary>
        public const ulong GET_VEHICLE_TYRES_CAN_BURST = 0x04a118052839f2cc;
        /// <summary>() : bool. Name: corroborated.</summary>
        public const ulong HAS_INSTANT_FILL_VEHICLE_POPULATION_FINISHED = 0xa1e703ced8fe2fe2;
        /// <summary>(int vehicleAsset) : bool. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong HAS_VEHICLE_ASSET_LOADED = 0xb436ec3746ca0cea;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong INSTANTLY_FILL_VEHICLE_POPULATION = 0xcfd94ed0e00ff24b;
        /// <summary>(Vehicle vehicle, Entity entity) : bool. Name: inferred-medium.</summary>
        public const ulong IS_ENTITY_ATTACHED_TO_HANDLER_FRAME = 0x1248df544d54c642;
        /// <summary>(Ped ped, Vehicle vehicle, int seatIndex, bool side, bool onEnter) : bool. Name: corroborated.</summary>
        public const ulong IS_ENTRY_POINT_FOR_SEAT_CLEAR = 0x0b5c14a87f22334d;
        /// <summary>(Vehicle vehicle, bool p1, bool p2, bool p3) : bool. Name: inferred-medium.</summary>
        public const ulong IS_HELI_PART_BROKEN = 0x573f05454566636a;
        /// <summary>(uint (hash) model) : bool. Name: corroborated.</summary>
        public const ulong IS_THIS_MODEL_A_BOAT = 0xa48bc4ea86630383;
        /// <summary>(uint (hash) model) : bool. Name: corroborated.</summary>
        public const ulong IS_THIS_MODEL_A_TRAIN = 0x3e120e8b03f73707;
        /// <summary>(Vehicle vehicle) : bool. Name: inferred-medium.</summary>
        public const ulong IS_VEHICLE_ALARM_ACTIVATED = 0xbadba0a62170658b;
        /// <summary>(Vehicle vehicle, bool p1) : bool. Name: inferred-high.</summary>
        public const ulong IS_VEHICLE_A_CONVERTIBLE = 0x4393c2f18484220c;
        /// <summary>(Vehicle vehicle, int doorId) : bool. Name: corroborated.</summary>
        public const ulong IS_VEHICLE_DOOR_FULLY_OPEN = 0xc3856ef8851e6eeb;
        /// <summary>(Vehicle vehicle, bool p1, bool p2) : bool. Name: corroborated.</summary>
        public const ulong IS_VEHICLE_DRIVEABLE = 0xf09d8c864792d64e;
        /// <summary>(Vehicle vehicle, int extraId) : bool. Name: inferred-medium.</summary>
        public const ulong IS_VEHICLE_EXTRA_TURNED_ON = 0xdae82bae3137eebd;
        /// <summary>(Vehicle vehicle) : bool. Name: corroborated.</summary>
        public const ulong IS_VEHICLE_IN_BURNOUT = 0x03f9f3b7c0afd657;
        /// <summary>(Vehicle vehicle, uint (hash) model) : bool. Name: corroborated.</summary>
        public const ulong IS_VEHICLE_MODEL = 0x385ddbaaffba5ab1;
        /// <summary>(Vehicle vehicle) : bool. Name: corroborated.</summary>
        public const ulong IS_VEHICLE_ON_ALL_WHEELS = 0xd69ab11ff2a2ee6a;
        /// <summary>(Vehicle vehicle, int seatIndex) : bool. Name: corroborated.</summary>
        public const ulong IS_VEHICLE_SEAT_FREE = 0x355b131b1fad3e4e;
        /// <summary>(Vehicle vehicle) : bool. Name: inferred-medium.</summary>
        public const ulong IS_VEHICLE_SIREN_AUDIO_ON = 0xc32047aeeaf9e21b;
        /// <summary>(Vehicle vehicle) : bool. Name: inferred-medium.</summary>
        public const ulong IS_VEHICLE_SIREN_ON = 0x2bd8340a7e0612f6;
        /// <summary>(Vehicle vehicle) : bool. Name: inferred-medium.</summary>
        public const ulong IS_VEHICLE_SPRAYABLE = 0x72a056e47f0055ec;
        /// <summary>(Vehicle vehicle) : bool. Name: inferred-medium.</summary>
        public const ulong IS_VEHICLE_STOLEN = 0x14e9193cddcca2cf;
        /// <summary>(Vehicle vehicle) : bool. Name: corroborated.</summary>
        public const ulong IS_VEHICLE_STOPPED = 0x8cecadbe873ccee5;
        /// <summary>(Vehicle vehicle) : bool. Name: inferred-medium.</summary>
        public const ulong IS_VEHICLE_STOPPED_AT_TRAFFIC_LIGHTS = 0xa6f8f9eadd35f464;
        /// <summary>(Vehicle vehicle) : bool. Name: inferred-high.</summary>
        public const ulong IS_VEHICLE_STUCK_ON_ROOF = 0x7a7fc329f4a12926;
        /// <summary>(Vehicle vehicle, int p1, int ms) : bool. Name: corroborated.</summary>
        public const ulong IS_VEHICLE_STUCK_TIMER_UP = 0x6c6afc3ae54568ac;
        /// <summary>(Vehicle vehicle, int wheelID, bool completely) : bool. Name: inferred-medium.</summary>
        public const ulong IS_VEHICLE_TYRE_BURST = 0x0522993d57192214;
        /// <summary>(Vehicle vehicle) : bool. Name: inferred-medium.</summary>
        public const ulong IS_VEHICLE_WEAPON_DISABLED = 0x8153e3b13d5ed0d2;
        /// <summary>(Vehicle vehicle, int windowIndex) : bool. Name: corroborated.</summary>
        public const ulong IS_VEHICLE_WINDOW_INTACT = 0xc1fa4ed3f186ef59;
        /// <summary>(Vehicle vehicle) : bool. Name: inferred-medium.</summary>
        public const ulong IS_VEHICLE_WRECKED = 0x3f617f44825b0699;
        /// <summary>(Vehicle forklift) : void. Name: inferred-medium.</summary>
        public const ulong LOWER_FORKLIFT_FORKS = 0x5b0d1bd10525d76c;
        /// <summary>(Vehicle vehicle, float value) : void. Name: corroborated.</summary>
        public const ulong MODIFY_VEHICLE_TOP_SPEED = 0x8b353295ca526c73;
        /// <summary>(int vehicleAsset) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REMOVE_VEHICLE_ASSET = 0xa4c70a527775b198;
        /// <summary>(int p0) : void. Name: inferred-medium.</summary>
        public const ulong REMOVE_VEHICLE_COMBAT_AVOIDANCE_AREA = 0xbcffb9aacdad9eae;
        /// <summary>(Vehicle vehicle, int windowIndex) : void. Name: corroborated.</summary>
        public const ulong REMOVE_VEHICLE_WINDOW = 0xea0d220e8ba0ea5d;
        /// <summary>(uint (hash) vehicleHash, int vehicleAsset) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong REQUEST_VEHICLE_ASSET = 0xb9f054c57e5ea7ee;
        /// <summary>(Vehicle vehicle) : void. Name: corroborated.</summary>
        public const ulong REQUEST_VEHICLE_HIGH_DETAIL_MODEL = 0x742ddca87b47e108;
        /// <summary>(Vehicle vehicle, int nullAttributes) : void. Name: corroborated.</summary>
        public const ulong RESET_VEHICLE_STUCK_TIMER = 0x70827749dcd674b9;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong RESET_VEHICLE_WHEELS = 0x2d591a002fdd2f1d;
        /// <summary>(Vehicle vehicle, int windowIndex) : void. Name: inferred-medium.</summary>
        public const ulong ROLL_DOWN_WINDOW = 0x295c2a6c00fd3840;
        /// <summary>(Vehicle vehicle) : void. Name: inferred-medium.</summary>
        public const ulong ROLL_DOWN_WINDOWS = 0x96baa334b9ddfc73;
        /// <summary>(Vehicle vehicle, int windowIndex) : void. Name: inferred-medium.</summary>
        public const ulong ROLL_UP_WINDOW = 0xda11ea31d6b94ba3;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_ALLOW_VEHICLE_EXPLODES_ON_CONTACT = 0x12821c6072cdcf5f;
        /// <summary>() : void. Name: corroborated.</summary>
        public const ulong SET_ALL_VEHICLE_GENERATORS_ACTIVE = 0x775fd3dbc2a69191;
        /// <summary>(Vector3 vec0, Vector3 vec1, bool toggle, bool p7) : void. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong SET_ALL_VEHICLE_GENERATORS_ACTIVE_IN_AREA = 0x62af3f33444ecb04;
        /// <summary>(float value) : void. Name: inferred-medium.</summary>
        public const ulong SET_AMBIENT_VEHICLE_RANGE_MULTIPLIER_THIS_FRAME = 0xfa3ff61b2cbda50c;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_BOAT_ANCHOR = 0xfa46d9a65154fbb0;
        /// <summary>(Vehicle vehicle, bool p1) : void. Name: inferred-high.</summary>
        public const ulong SET_BOAT_DISABLE_AVOIDANCE = 0xc680d1b468e61ab3;
        /// <summary>(Vehicle p0, bool p1) : void. Name: inferred-medium.</summary>
        public const ulong SET_BOAT_IGNORE_LAND_PROBES = 0x5cfcf7e3ad0088ed;
        /// <summary>(Vehicle vehicle, float value) : void. Name: corroborated.</summary>
        public const ulong SET_BOAT_LOW_LOD_ANCHOR_DISTANCE = 0xaaf295601cd9eacd;
        /// <summary>(Vehicle vehicle, bool p1, bool p2) : void. Name: corroborated.</summary>
        public const ulong SET_BOAT_REMAINS_ANCHORED_WHILE_PLAYER_IS_DRIVER = 0xfa65c858d7988e0c;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_BOAT_SINKS_WHEN_WRECKED = 0x5fee15e29d592ce8;
        /// <summary>(Vehicle vehicle, bool p1) : void. Name: corroborated.</summary>
        public const ulong SET_CAN_ADJUST_GROUND_CLEARANCE = 0x12bf570b582320b2;
        /// <summary>(bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_DISABLE_RANDOM_TRAINS_THIS_FRAME = 0x178990082bd779fc;
        /// <summary>(Vehicle vehicle, bool p1) : void. Name: corroborated.</summary>
        public const ulong SET_DISABLE_SUPERDUMMY = 0x2646bdfde8e92878;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_DISABLE_VEHICLE_ENGINE_FIRES = 0xd4f946a12eb911a0;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_DISABLE_VEHICLE_PETROL_TANK_DAMAGE = 0x5dffe3eba86a0418;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_DISABLE_VEHICLE_PETROL_TANK_FIRES = 0xe64fb50048f67954;
        /// <summary>(Vehicle vehicle, bool p1) : void. Name: corroborated.</summary>
        public const ulong SET_DONT_ALLOW_PLAYER_TO_ENTER_VEHICLE_IF_LOCKED_FOR_PLAYER = 0x36fc48f69c23e0dd;
        /// <summary>(Vehicle vehicle, int doorId, bool isBreakable) : void. Name: corroborated.</summary>
        public const ulong SET_DOOR_ALLOWED_TO_BE_BROKEN_OFF = 0xbdd07fb3f7e04629;
        /// <summary>(bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_ENABLE_VEHICLE_SLIPSTREAMING = 0x20d901cf8c0e1b09;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_FORCE_HD_VEHICLE = 0xedca3a43f7a24c2b;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_FORCE_VEHICLE_ENGINE_DAMAGE_BY_BULLET = 0xe1e235938071d4ec;
        /// <summary>(struct train, bool p1) : void. Name: corroborated.</summary>
        public const ulong SET_MISSION_TRAIN_AS_NO_LONGER_NEEDED = 0xb64b641744189b7c;
        /// <summary>(Vehicle train, Vector3 coords, float f2) : void. Name: inferred-high.</summary>
        public const ulong SET_MISSION_TRAIN_COORDS = 0xadcbb200795b4854;
        /// <summary>(float multiplier) : void. Name: corroborated.</summary>
        public const ulong SET_PARKED_VEHICLE_DENSITY_MULTIPLIER_THIS_FRAME = 0xc729e2b501205689;
        /// <summary>(bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_RANDOM_BOATS = 0xb1c924780bb2bb92;
        /// <summary>(bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_RANDOM_TRAINS = 0x817d5675eea93911;
        /// <summary>(float multiplier) : void. Name: corroborated.</summary>
        public const ulong SET_RANDOM_VEHICLE_DENSITY_MULTIPLIER_THIS_FRAME = 0x6f1e15f3e06e2bbb;
        /// <summary>(Vehicle vehicle, float ratio) : void. Name: inferred-medium.</summary>
        public const ulong SET_SPECIAL_FLIGHT_MODE_RATIO = 0x097595d7b800f25d;
        /// <summary>(Vehicle train, float speed) : void. Name: corroborated.</summary>
        public const ulong SET_TRAIN_CRUISE_SPEED = 0x169486c3fefde14d;
        /// <summary>(Vehicle train, float speed) : void. Name: corroborated.</summary>
        public const ulong SET_TRAIN_SPEED = 0x0833504420459440;
        /// <summary>(Vehicle train, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_TRAIN_STOPS_FOR_STATIONS = 0x55e0ff6ebe7d3fc8;
        /// <summary>(Vehicle vehicle, float transformRate) : void. Name: inferred-medium.</summary>
        public const ulong SET_TRANSFORM_RATE_FOR_ANIMATION = 0x99464807e038e5ff;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_ACTIVE_DURING_PLAYBACK = 0xcee10c4718b0d4ad;
        /// <summary>(Vehicle vehicle, int toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_ACTIVE_FOR_PED_NAVIGATION = 0x10f7701f2cdfdc59;
        /// <summary>(Vehicle vehicle, bool p1) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_ACT_AS_IF_HAS_SIREN_ON = 0x313396396bbc68b5;
        /// <summary>(Vehicle vehicle, bool p1) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_ACT_AS_IF_HIGH_SPEED_FOR_FRAG_SMASHING = 0x17df6be4854eee0a;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_AI_CAN_USE_EXCLUSIVE_SEATS = 0x0598eef1f76c2504;
        /// <summary>(Vehicle vehicle, bool state) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_ALARM = 0xaf1b44ade11a2ab3;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_ALLOW_HOMING_MISSLE_LOCKON = 0x957cf746edbf17a6;
        /// <summary>(Vehicle vehicle, bool p2) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_ALLOW_HOMING_MISSLE_LOCKON_SYNCED = 0x330984446da4d737;
        /// <summary>(Vehicle vehicle, bool p1, bool p2) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_AUTOMATICALLY_ATTACHES = 0xe326bd21afecab6a;
        /// <summary>(Vehicle vehicle, float value) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_BODY_HEALTH = 0x0d73985faa33551b;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_BURNOUT = 0x59d3075d3cda5945;
        /// <summary>(Vehicle vehicle, bool state) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_CAN_BE_TARGETTED = 0x4bb523e9fadab45f;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: inferred-high.</summary>
        public const ulong SET_VEHICLE_CAN_BE_USED_BY_FLEEING_PEDS = 0x1bb2a2c634077da9;
        /// <summary>(Vehicle vehicle, bool state) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_CAN_BE_VISIBLY_DAMAGED = 0x17eeabe3b407ece5;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_CAN_BREAK = 0x4b9b99ee3a1262a6;
        /// <summary>(Vehicle vehicle, float value) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_CHEAT_POWER_INCREASE = 0xad41e5e73182066b;
        /// <summary>(float multiplier) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_DENSITY_MULTIPLIER_THIS_FRAME = 0x03d84ecc9f9c8b14;
        /// <summary>(Vehicle vehicle, float dirtLevel) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_DIRT_LEVEL = 0x116ea2f58a73cb9f;
        /// <summary>(Vehicle vehicle, int doorLockStatus) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_DOORS_LOCKED = 0xf8a2aa2669087595;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_DOORS_LOCKED_FOR_ALL_PLAYERS = 0x56b70723dc7e6882;
        /// <summary>(long any0, long vehicle, long player, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_DOORS_LOCKED_FOR_PLAYER = 0x047290f0ca65715e;
        /// <summary>(Vehicle vehicle, bool closeInstantly) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_DOORS_SHUT = 0xa4ee0da55b00329b;
        /// <summary>(Vehicle vehicle, int doorId, bool deleteDoor) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_DOOR_BROKEN = 0x5e39287f699930df;
        /// <summary>(Vehicle vehicle, int doorId, int speed, float angle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_DOOR_CONTROL = 0x457eb1302a80ef14;
        /// <summary>(Vehicle vehicle, int doorId, bool p2, bool p3, bool p4) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_DOOR_LATCHED = 0x14ced5c3f9075dfd;
        /// <summary>(Vehicle vehicle, int doorId, bool loose, bool openInstantly) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_DOOR_OPEN = 0x5b98dbedaaf31c6d;
        /// <summary>(Vehicle vehicle, int doorId, bool closeInstantly) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_DOOR_SHUT = 0xe02f15f695c3db46;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_ENGINE_CAN_DEGRADE = 0x58e3d977b71b3ec8;
        /// <summary>(Vehicle vehicle, float health) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_ENGINE_HEALTH = 0x74b9ab107423a466;
        /// <summary>(Vehicle vehicle, bool value, bool instantly, bool disableAutoStart) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_ENGINE_ON = 0x3465d18749b305eb;
        /// <summary>(Vehicle vehicle, Ped ped, int index) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_EXCLUSIVE_DRIVER = 0xc46b9c49394640ed;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_EXPLODES_ON_HIGH_EXPLOSION_DAMAGE = 0x989e1e5c5bfd6c63;
        /// <summary>(Vehicle vehicle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_FIXED = 0x562e51a9867eed7d;
        /// <summary>(Vehicle vehicle, float speed, bool b2) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_FORWARD_SPEED = 0x60ed09180606d50b;
        /// <summary>(Vehicle vehicle, float friction) : void. Name: inferred-high.</summary>
        public const ulong SET_VEHICLE_FRICTION_OVERRIDE = 0x080b82b65dbb2dcf;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_FULLBEAM = 0x9408ec238c9c66b2;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_GRAVITY = 0x588adbcc60b33179;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_HANDBRAKE = 0x3b1668ef6e41ae51;
        /// <summary>(Vehicle vehicle, bool owned) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_HAS_BEEN_OWNED_BY_PLAYER = 0x12c6863a44a5c057;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: inferred-high.</summary>
        public const ulong SET_VEHICLE_HAS_MUTED_SIRENS = 0xa8f21f3c1960bf50;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_HAS_STRONG_AXLES = 0x5ba55e03daddac37;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_HAS_UNBREAKABLE_LIGHTS = 0xfd75fa0d36fc7aa1;
        /// <summary>(Vehicle vehicle, bool turnSignal, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_INDICATOR_LIGHTS = 0x1561a233a564614a;
        /// <summary>(Vehicle vehicle, int doorId, int doorLockStatus) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_INDIVIDUAL_DOORS_LOCKED = 0x6a33bf09560e28ae;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_INFLUENCES_WANTED_LEVEL = 0x02afe25d3e7bd0bf;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: inferred-high.</summary>
        public const ulong SET_VEHICLE_INTERIORLIGHT = 0x0a0eb658a09199b2;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_IS_CONSIDERED_BY_PLAYER = 0x93a7da1aab7ff2c7;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: inferred-high.</summary>
        public const ulong SET_VEHICLE_IS_RACING = 0x8b9e8081d61ec556;
        /// <summary>(Vehicle vehicle, bool isStolen) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_IS_STOLEN = 0x200da36593cd037e;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_KEEP_ENGINE_ON_WHEN_ABANDONED = 0x17c5dc7ceab64580;
        /// <summary>(Vehicle vehicle, int state) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_LIGHTS = 0x6ad351829d60f5f1;
        /// <summary>(Vehicle vehicle, bool b1) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_LIGHT_MULTIPLIER = 0xd5cb7cbd91099b78;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_LIMIT_SPEED_WHEN_PLAYER_INACTIVE = 0x79114035708a6be3;
        /// <summary>(Vehicle vehicle, float multiplier) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_LOD_MULTIPLIER = 0x615133f0a0a1d4e4;
        /// <summary>(Vehicle vehicle, float speed) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_MAX_SPEED = 0xd264ee6c33562751;
        /// <summary>(uint (hash) model, bool suppressed) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_MODEL_IS_SUPPRESSED = 0x7991d342a806da20;
        /// <summary>(Vehicle vehicle, int modKit) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_MOD_KIT = 0x3a33f4f946fa55ee;
        /// <summary>(Vehicle vehicle, bool p1) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_NOT_STEALABLE_AMBIENTLY = 0xa654094df6368f51;
        /// <summary>(Vehicle vehicle, bool b1, int i2, bool p1) : bool. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_ON_GROUND_PROPERLY = 0xfe1f80ad8d9cccda;
        /// <summary>(Vehicle vehicle, bool killDriver, bool explodeOnImpact, Entity entity3) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_OUT_OF_CONTROL = 0x6f3c6ea75e7d4d13;
        /// <summary>(Vehicle vehicle, float health) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_PETROL_TANK_HEALTH = 0x1c4136b3954d6e71;
        /// <summary>(Vehicle vehicle, bool b1, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_PROVIDES_COVER = 0x70e8de0b9ad8edb8;
        /// <summary>(Ped p1, Entity p2, Entity p3, bool p4, bool p5) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_SHOOT_AT_TARGET = 0x99a4c19248641873;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_STAYS_FROZEN_WHEN_CLEANED_UP = 0x1f7f88dedc5c5479;
        /// <summary>(Vehicle vehicle, float value) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_STEER_BIAS = 0x1611b03c7b2551ee;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_STOP_INSTANTLY_WHEN_PLAYER_INACTIVE = 0xb7af8a9837b1ec7b;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_STRONG = 0x36077fc254ceaaea;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_TYRES_CAN_BURST = 0xcaef901a142f5b16;
        /// <summary>(Vehicle vehicle, int index, bool onRim, float p3) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_TYRE_BURST = 0x7ebef0d1e7e88c8d;
        /// <summary>(Vehicle vehicle, int tyreIndex) : void. Name: inferred-medium.</summary>
        public const ulong SET_VEHICLE_TYRE_FIXED = 0xe96df8fd94b93678;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_UNDRIVEABLE = 0x8ec5d56b9177b454;
        /// <summary>(Vehicle vehicle, bool enabled) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_WHEELS_CAN_BREAK = 0xfd8a04887c6ec83b;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_VEHICLE_WHEELS_CAN_BREAK_OFF_WHEN_BLOW_UP = 0x8654434e3b9d386c;
        /// <summary>(Vehicle vehicle, bool enabled) : void. Name: inferred-medium.</summary>
        public const ulong SET_WHEELIE_ENABLED = 0x8fb505306d7a104c;
        /// <summary>(Vehicle vehicle, float time) : void. Name: inferred-medium.</summary>
        public const ulong SKIP_TIME_IN_PLAYBACK_RECORDED_VEHICLE = 0xab0eae71bc5183fc;
        /// <summary>(Vehicle vehicle) : void. Name: corroborated.</summary>
        public const ulong STOP_BRINGING_VEHICLE_TO_HALT = 0x0225e7d183f9ccf4;
        /// <summary>(Vehicle vehicle) : void. Name: inferred-medium.</summary>
        public const ulong STOP_PLAYBACK_RECORDED_VEHICLE = 0x528b413d75a2e3e8;
        /// <summary>(Vehicle vehicle, bool toggle) : void. Name: inferred-medium.</summary>
        public const ulong SUPPRESS_NEONS_ON_VEHICLE = 0x2d3301dffc5a2b99;
        /// <summary>(Vehicle vehicle) : void. Name: inferred-medium.</summary>
        public const ulong TRACK_VEHICLE_VISIBILITY = 0x868063aaec38e430;
        /// <summary>(long any0, long any1, long any2, long any3, struct ref4, long any5, long any6, long any7, struct ref8, long any9, long any10, long any11, long any12, int i13) : long. Name: inferred-medium.</summary>
        public const ulong VI_CREATE_VEHICLE_ASYNC = 0xe964952958def7b3;
        /// <summary>(uint (hash) trainConfig) : uint (hash). Name: guide.</summary>
        public const ulong _GET_NUM_CARS_FROM_TRAIN_CONFIG = 0xa357b0379cabdc2a;
        /// <summary>(Vehicle train) : Entity. Name: guide.</summary>
        public const ulong _GET_TRAIN_CAR = 0x5e32af5a98e5f836;
        /// <summary>(Vehicle train) : int. Name: guide.</summary>
        public const ulong _GET_TRAIN_CARRIAGE_TRAILER_NUMBER = 0x3ced96829f482e23;
        /// <summary>(uint (hash) trainConfig, int trainCarIndex) : uint (hash). Name: guide.</summary>
        public const ulong _GET_TRAIN_MODEL_FROM_TRAIN_CONFIG_BY_CAR_INDEX = 0x60660f2a720a095e;
        /// <summary>(Vehicle train) : bool. Name: guide.</summary>
        public const ulong _HAS_TRAIN_LOADED = 0x2af6dfa142c3b5d1;
        /// <summary>(Vehicle vehicle, float f1, float f2) : bool. Name: guide.</summary>
        public const ulong _IS_BOAT_GROUNDED = 0x89dd2f14cf2794d4;
        /// <summary>(Vehicle vehicle) : bool. Name: guide.</summary>
        public const ulong _IS_VEHICLE_BROUGHT_TO_HALT = 0xfc25f193bfbad843;
        /// <summary>(Vehicle vehicle, int doorId) : bool. Name: guide.</summary>
        public const ulong _IS_VEHICLE_DOOR_BROKEN = 0xfd52cbfd168644a9;
        /// <summary>(int volume, bool b1, bool toggle) : void. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _SET_ALL_VEHICLE_GENERATORS_DISABLED_FOR_VOLUME = 0x0f2d2b4abdb00346;
        /// <summary>(Vehicle vehicle, bool b1, bool b2, int i3) : void. Name: guide.</summary>
        public const ulong _SET_CARGO_COMPARTMENT_OPEN = 0x962f0852091c2c77;
        /// <summary>(Vehicle train, bool enabled) : void. Name: guide.</summary>
        public const ulong _SET_TRAIN_DESTRUCTION_ENABLED = 0x866f7f5ff81d1de1;
        /// <summary>(Vehicle train) : void. Name: guide.</summary>
        public const ulong _SET_TRAIN_LEAVE_STATION = 0x88b978908781bcb8;
        /// <summary>(Vehicle vehicle, float mudLevel) : void. Name: guide.</summary>
        public const ulong _SET_VEHICLE_MUD_LEVEL = 0x9b34cd75b2ea1b68;
        /// <summary>(Vehicle vehicle, Vector3 start, Vector3 end) : void. Name: guide.</summary>
        public const ulong _SET_VEHICLE_ROAD_LINK_FORCED = 0x29fd7ac33d19d987;
        /// <summary>(Vehicle vehicle, float wetLevel) : void. Name: guide.</summary>
        public const ulong _SET_VEHICLE_WET_LEVEL = 0x9042e078a5544f60;
        /// <summary>(Vehicle train, int whistleSequence, bool p2, bool p3) : void. Name: guide.</summary>
        public const ulong _TRIGGER_TRAIN_WHISTLE = 0x9ca33d4d301edd13;
    }
    public static class VOLUME
    {
        /// <summary>() : int. Name: corroborated. Needs a script thread: refused.</summary>
        public const ulong CREATE_VOLUME_AGGREGATE = 0x2ed60ef9a6090a3e;
        /// <summary>(int volume) : void. Name: corroborated.</summary>
        public const ulong DELETE_VOLUME = 0xa3b9c5acbc079810;
        /// <summary>(int volume) : bool. Name: corroborated.</summary>
        public const ulong DOES_VOLUME_EXIST = 0x124ccd5c6d5872f4;
        /// <summary>(int volume) : Vector3. Name: corroborated.</summary>
        public const ulong GET_VOLUME_COORDS = 0xc59d079908f0fffe;
        /// <summary>(int volLockRequestId) : int. Name: corroborated.</summary>
        public const ulong GET_VOLUME_LOCK_REQUEST_STATUS = 0xba0a7dfd4cc59fbc;
        /// <summary>(int volume) : Vector3. Name: corroborated.</summary>
        public const ulong GET_VOLUME_ROTATION = 0xeb76eedde798a436;
        /// <summary>(int volume) : Vector3. Name: corroborated.</summary>
        public const ulong GET_VOLUME_SCALE = 0xbe922981c1d5da4d;
        /// <summary>(int volume, Vector3 coords) : bool. Name: corroborated.</summary>
        public const ulong IS_POINT_IN_VOLUME = 0xef3a3f140da958ad;
        /// <summary>(int volume, Vector3 pos) : bool. Name: corroborated.</summary>
        public const ulong SET_VOLUME_COORDS = 0x9ea3cc21abe47a89;
        /// <summary>(int volume, Vector3 rot) : bool. Name: corroborated.</summary>
        public const ulong SET_VOLUME_ROTATION = 0xe4a90fbe5f830e4d;
        /// <summary>(int volume, Vector3 scale) : bool. Name: corroborated.</summary>
        public const ulong SET_VOLUME_SCALE = 0x3bf81dc25b916742;
        /// <summary>(int volume, int aggregate) : void. Name: guide.</summary>
        public const ulong _ADD_BOUNDS_TO_AGGREGATE_VOLUME = 0x7d72588c91f2c3c0;
        /// <summary>(uint (hash) volumeType, Vector3 coords, Vector3 rot, Vector3 scale, bool b4) : int. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _CREATE_ANTI_GRIEF_VOLUME = 0xea99ca4ef14873d4;
        /// <summary>(long p6, Vector3 vec1, Vector3 vec2, Vector3 vec3, long p10, long p11, long p12, bool p13, bool p14) : int. Name: guide.</summary>
        public const ulong _CREATE_SPEED_VOLUME = 0x51891f834418971c;
        /// <summary>(uint (hash) volumeType, Vector3 coords, Vector3 rot, Vector3 scale) : int. Name: guide. Needs a script thread: refused.</summary>
        public const ulong _CREATE_VOLUME_BY_HASH = 0xe5062379afdfdd05;
        /// <summary>(int volume, out Vector3 min, out Vector3 max) : void. Name: guide.</summary>
        public const ulong _GET_VOLUME_BOUNDS = 0x0d239f60a8c8e665;
        /// <summary>(int volLockRequestId) : bool. Name: guide.</summary>
        public const ulong _IS_VOLUME_LOCK_REQUEST_VALID_2 = 0x594e7932095759ad;
        /// <summary>(int volLock, Vector3 coords) : void. Name: guide.</summary>
        public const ulong _MODIFY_VOLUME_LOCK_LOCATION = 0x48f1c0cf13bc3d00;
        /// <summary>(int i0, int volLockRequestId) : void. Name: guide.</summary>
        public const ulong _RELEASE_LOCK_VOLUME = 0x1bb6e1ee02013391;
    }
    public static class WATER
    {
        /// <summary>(Vector3 coords, out Vector3 height) : bool. Name: corroborated.</summary>
        public const ulong GET_WATER_HEIGHT = 0xd77ec09603574dc0;
        /// <summary>(Vector3 coords, out Vector3 height) : bool. Name: corroborated.</summary>
        public const ulong GET_WATER_HEIGHT_NO_WAVES = 0x5d9d3fc0230c96f5;
        /// <summary>(float height) : void. Name: inferred-medium.</summary>
        public const ulong SET_CALMED_WAVE_HEIGHT_SCALER = 0x72311b09cc69cacf;
        /// <summary>(Vector3 coords, int flags, out Vector3 waterHeight) : uint (hash). Name: corroborated.</summary>
        public const ulong TEST_VERTICAL_PROBE_AGAINST_ALL_WATER = 0xe1cebd1dd4cbae05;
    }
    public static class WEAPON
    {
        /// <summary>(Ped ped) : void. Name: corroborated.</summary>
        public const ulong CLEAR_PED_LAST_WEAPON_DAMAGE = 0x39a0971bf78270b4;
        /// <summary>(Ped ped, struct outGUID, bool p2, bool p3) : void. Name: corroborated.</summary>
        public const ulong GET_BEST_PED_SHORTARM_GUID = 0xb83308c90ad426b4;
        /// <summary>(Ped ped, bool p1, bool p2) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_BEST_PED_WEAPON = 0x7477751d7b7c1671;
        /// <summary>(Ped ped, out hash weaponHash) : bool. Name: corroborated.</summary>
        public const ulong GET_CURRENT_PED_VEHICLE_WEAPON = 0x32c7cd23efe8a7d4;
        /// <summary>(Ped ped, out hash weaponHash, int i2, bool doDeadCheck) : bool. Name: corroborated.</summary>
        public const ulong GET_CURRENT_PED_WEAPON = 0x465fe2abc5781bb4;
        /// <summary>(Ped ped, int attachPoint) : Entity. Name: corroborated.</summary>
        public const ulong GET_CURRENT_PED_WEAPON_ENTITY_INDEX = 0x650f4a03c4c6f56c;
        /// <summary>(Ped ped, out int ammo, uint (hash) weaponHash) : bool. Name: corroborated.</summary>
        public const ulong GET_MAX_AMMO = 0x85df36cc23e9edd3;
        /// <summary>(Ped ped, uint (hash) weaponHash) : int. Name: corroborated.</summary>
        public const ulong GET_MAX_AMMO_IN_CLIP = 0x15769d055c723003;
        /// <summary>(Ped ped, uint (hash) ammoTypeHash) : int. Name: corroborated.</summary>
        public const ulong GET_PED_AMMO_BY_TYPE = 0xaa86b93ec62ddfce;
        /// <summary>(Ped ped, uint (hash) weaponHash) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_PED_AMMO_TYPE_FROM_WEAPON = 0xcd94608b80152c74;
        /// <summary>(Ped ped, int attachPoint, int i2, bool b3) : bool. Name: corroborated.</summary>
        public const ulong GET_PED_WEAPON_GUID_AT_ATTACH_POINT = 0xa71add9a96d61dde;
        /// <summary>(uint (hash) weaponHash) : uint (hash). Name: corroborated.</summary>
        public const ulong GET_WEAPONTYPE_GROUP = 0xae6600da1235eb35;
        /// <summary>(Ped ped) : Object. Name: corroborated.</summary>
        public const ulong GET_WEAPON_OBJECT_FROM_PED = 0x4bfa2ee339598764;
        /// <summary>(Object weapon) : int. Name: inferred-medium.</summary>
        public const ulong GET_WEAPON_OBJECT_TINT_INDEX = 0xcbf8b37fbb89eb79;
        /// <summary>(Ped ped, uint (hash) weaponHash, int p2, bool onlyCheckPlayerInventory) : bool. Name: corroborated.</summary>
        public const ulong HAS_PED_GOT_WEAPON = 0x770bd74372134fd0;
        /// <summary>(Ped driver, Vehicle vehicle, uint (hash) weaponHash, int p3) : bool. Name: inferred-medium.</summary>
        public const ulong HAS_VEHICLE_GOT_PROJECTILE_ATTACHED = 0xb82ff7b0b35a7223;
        /// <summary>(Ped ped, int toggle) : void. Name: inferred-medium.</summary>
        public const ulong HIDE_PED_WEAPON_FOR_SCRIPTED_CUTSCENE = 0x68f53f867a8bbed0;
        /// <summary>(Ped ped, int typeFlags) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_ARMED = 0xf5c1568e3496f097;
        /// <summary>(Ped ped, uint (hash) weaponHash) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_CARRYING_WEAPON = 0x2bd74aad0d65e791;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong IS_PED_WEAPON_READY_TO_SHOOT = 0x0d0d98b647f35d6b;
        /// <summary>(uint (hash) weaponHash) : bool. Name: corroborated.</summary>
        public const ulong IS_WEAPON_A_GUN = 0x114246a28fa41d68;
        /// <summary>(uint (hash) weaponHash) : bool. Name: corroborated.</summary>
        public const ulong IS_WEAPON_MELEE_WEAPON = 0x2bdfbf256a6c7c23;
        /// <summary>(uint (hash) weaponHash) : bool. Name: corroborated.</summary>
        public const ulong IS_WEAPON_PISTOL = 0xce1125492239b0a1;
        /// <summary>(uint (hash) weaponHash) : bool. Name: inferred-medium.</summary>
        public const ulong IS_WEAPON_REPEATER = 0x4ff564622cf523fa;
        /// <summary>(uint (hash) weaponHash) : bool. Name: corroborated.</summary>
        public const ulong IS_WEAPON_REVOLVER = 0xa57dcd443ded0e2f;
        /// <summary>(uint (hash) weaponHash) : bool. Name: corroborated.</summary>
        public const ulong IS_WEAPON_RIFLE = 0x81403bdff57dce84;
        /// <summary>(uint (hash) weaponHash) : bool. Name: corroborated.</summary>
        public const ulong IS_WEAPON_SHOTGUN = 0xb1316a2a38ac79e8;
        /// <summary>(uint (hash) weaponHash) : bool. Name: corroborated.</summary>
        public const ulong IS_WEAPON_VALID = 0xa30ccb4c6c838ee9;
        /// <summary>(Ped ped, bool p1, int attachPoint, bool p3, bool p4) : Entity. Name: corroborated.</summary>
        public const ulong MAKE_PED_DROP_WEAPON = 0x1afd2c98310b39a2;
        /// <summary>(Ped ped) : bool. Name: corroborated.</summary>
        public const ulong MAKE_PED_RELOAD = 0x008104ec861e1aee;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_ALLOW_ANY_WEAPON_DROP = 0x9827464987fcf387;
        /// <summary>(Ped ped, uint (hash) weaponHash, int ammo) : bool. Name: corroborated.</summary>
        public const ulong SET_AMMO_IN_CLIP = 0x29a34b68232d56cb;
        /// <summary>(Ped ped, uint (hash) weaponHash) : bool. Name: corroborated.</summary>
        public const ulong SET_CURRENT_PED_VEHICLE_WEAPON = 0x3d3c62558a3aa67c;
        /// <summary>(Ped ped, uint (hash) weaponHash, bool equipNow, int attachPoint, bool p4, bool p5, int i6) : void. Name: corroborated.</summary>
        public const ulong SET_CURRENT_PED_WEAPON = 0xab6883f352096d4d;
        /// <summary>(Ped ped, struct weaponUid, bool p2, int i3, bool p3, bool p4, int p5) : void. Name: corroborated.</summary>
        public const ulong SET_CURRENT_PED_WEAPON_BY_GUID = 0xc2a86dc7ed046a01;
        /// <summary>(Ped ped, uint (hash) ammoTypeHash, int ammo, uint (hash) hash3) : void. Name: corroborated.</summary>
        public const ulong SET_PED_AMMO_BY_TYPE = 0xee189281a02e1e0f;
        /// <summary>(Ped ped, float xBias, float yBias) : void. Name: inferred-high.</summary>
        public const ulong SET_PED_CHANCE_OF_FIRING_BLANKS = 0x6dd4fce4589628ac;
        /// <summary>(Ped ped, bool deselectWeapon, bool p3, bool p4) : void. Name: corroborated.</summary>
        public const ulong SET_PED_CURRENT_WEAPON_VISIBLE = 0x0212658ff8da5b33;
        /// <summary>(Ped ped, uint (hash) weaponHash, Vector3 vec2, bool ammoCount) : void. Name: corroborated.</summary>
        public const ulong SET_PED_DROPS_INVENTORY_WEAPON = 0xff803f19df75e777;
        /// <summary>(Ped ped, int i1, bool toggle) : void. Name: guide-order-conflict.</summary>
        public const ulong SET_PED_DROPS_WEAPONS_WHEN_DEAD = 0xe2e62e57b89518d3;
        /// <summary>(Ped ped, bool toggle) : void. Name: corroborated.</summary>
        public const ulong SET_PED_INFINITE_AMMO_CLIP = 0x494358be0455e1f9;
        /// <summary>(long any0, long any1, long any2, long any3, long any4, long any5, long any6, long any7, long any8, long any9, long any10, long any11, long any12, long any13, long any14, long any15, long any16, long any17, long any18, int i19) : long. Name: inferred-medium.</summary>
        public const ulong VI_CREATE_WORLD_ITEM_ASYNC = 0x369b62e9f091ca37;
        /// <summary>(Entity entity0, struct ref1, long any2, struct ref3, long any4, long any5, long any6, long any7, int i8) : long. Name: inferred-medium.</summary>
        public const ulong VI_GIVE_ITEM_TO_PED_ASYNC = 0xf6b90b9a3b4f8493;
        /// <summary>(Ped ped, out int ammo, struct inventoryUid) : bool. Name: guide.</summary>
        public const ulong _GET_AMMO_IN_CLIP_BY_INVENTORY_UID = 0x767f0ae99870ff7a;
        /// <summary>(Ped ped, struct itemGuid) : int. Name: guide.</summary>
        public const ulong _GET_AMMO_IN_PED_WEAPON_FROM_GUID = 0xde0ae69bb7dc0ec5;
        /// <summary>(uint (hash) weaponHash) : uint (hash). Name: guide.</summary>
        public const ulong _GET_AMMO_RECOMMENDED_TYPE_FOR_WEAPON = 0x70ceed7d1368efe5;
        /// <summary>(Ped ped, uint (hash) weaponGroup, bool p2, bool p3) : uint (hash). Name: guide.</summary>
        public const ulong _GET_BEST_PED_WEAPON_IN_GROUP = 0x6718391760986d62;
        /// <summary>(Ped ped, bool p1, struct guidPrimary, bool b3) : void. Name: guide.</summary>
        public const ulong _GET_BEST_PED_WEAPON_IN_INVENTORY = 0xeb3717478467aff9;
        /// <summary>(Ped ped, struct weaponGuid) : uint (hash). Name: guide.</summary>
        public const ulong _GET_CURRENT_AMMO_TYPE_FROM_GUID = 0xa9a929595062e985;
        /// <summary>(Ped ped, Object weaponObject) : uint (hash). Name: guide.</summary>
        public const ulong _GET_CURRENT_PED_WEAPON_AMMO_TYPE = 0xcaa011ec8184e65b;
        /// <summary>(Ped ped) : uint (hash). Name: guide.</summary>
        public const ulong _GET_DEFAULT_UNARMED_WEAPON_HASH = 0x12d191def700ef66;
        /// <summary>(Ped ped) : uint (hash). Name: guide.</summary>
        public const ulong _GET_PED_CURRENT_HELD_WEAPON = 0xa8fed2547bda3a0f;
        /// <summary>(Ped ped, uint (hash) hash1, uint (hash) weaponCollection) : void. Name: guide.</summary>
        public const ulong _GIVE_WEAPON_COLLECTION_TO_PED = 0x338da2fb7665fb50;
        /// <summary>(Ped ped, int p0, bool immediately) : void. Name: guide.</summary>
        public const ulong _HIDE_PED_WEAPONS = 0x21c39c1303337791;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _IS_PED_CURRENT_WEAPON_HOLSTERED = 0x272efad142263dca;
        /// <summary>(uint (hash) weaponHash) : bool. Name: guide.</summary>
        public const ulong _IS_WEAPON_BINOCULARS = 0x895ead2037acdcf1;
        /// <summary>(uint (hash) weaponHash) : bool. Name: guide.</summary>
        public const ulong _IS_WEAPON_KIT = 0x57ab07049545284f;
        /// <summary>(uint (hash) weaponHash) : bool. Name: guide.</summary>
        public const ulong _IS_WEAPON_KIT_2 = 0x6b750f9db61bfb7c;
        /// <summary>(uint (hash) weaponHash) : bool. Name: guide.</summary>
        public const ulong _IS_WEAPON_KNIFE = 0x936ee6a686d1c108;
        /// <summary>(uint (hash) weaponHash) : bool. Name: guide.</summary>
        public const ulong _IS_WEAPON_ONE_HANDED = 0x478505f826aa011b;
        /// <summary>(uint (hash) weaponHash) : bool. Name: guide.</summary>
        public const ulong _IS_WEAPON_SILENT = 0xf5c837d4a7f62435;
        /// <summary>(uint (hash) weaponHash) : bool. Name: guide.</summary>
        public const ulong _IS_WEAPON_SNIPER = 0x7bfb8d1a95299ab7;
        /// <summary>(uint (hash) weaponHash) : bool. Name: guide.</summary>
        public const ulong _IS_WEAPON_THROWABLE = 0xed257deecf183e94;
        /// <summary>(uint (hash) weaponHash) : bool. Name: guide.</summary>
        public const ulong _IS_WEAPON_TWO_HANDED = 0x130c62fefaa9162d;
        /// <summary>(Ped ped) : bool. Name: guide.</summary>
        public const ulong _REFILL_AMMO_IN_CURRENT_PED_WEAPON = 0x543faa0bf5d54848;
        /// <summary>(Ped ped) : void. Name: guide.</summary>
        public const ulong _REMOVE_ALL_PED_AMMO = 0x14344debe47c3f21;
        /// <summary>(Ped ped, struct weaponGuid, uint (hash) removeReason) : int. Name: guide.</summary>
        public const ulong _REMOVE_WEAPON_FROM_PED_BY_GUID = 0x6e7eeb7aae3c48ea;
        /// <summary>(Ped ped, uint (hash) weaponHash, uint (hash) ammoHash) : void. Name: guide.</summary>
        public const ulong _SET_AMMO_TYPE_FOR_PED_WEAPON = 0xadc7cc1d3363bc6c;
        /// <summary>(Ped ped, int attachPoint, bool visible) : void. Name: guide.</summary>
        public const ulong _SET_PED_WEAPON_ATTACH_POINT_VISIBILITY = 0xa3f368f3981de533;
    }
}
